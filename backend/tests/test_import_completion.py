"""Desktop format parity, row atomicity, cancellation, retention and recovery."""
import base64
import json
from datetime import timedelta
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED

import pytest
from sqlalchemy import event
from app.context import OrganizationContext, get_organization_context
from app import imports
from app.import_dispatcher import dispatch_once
from app.import_files import parse_xlsx, xlsx_template
from src.core.time import utc_now
from src.database.models import (AuditLog, Employee, ImportJob, OrgUnit, Title,
    Commendation, CommendationEmployee, Sanction, PerformanceScore)
from tests.test_imports import jobs, csv_text, submit
from tests.test_employees import api


def onboarding(**overrides):
    row = dict(first_name='Synthetic', last_name='Onboarding', degree='BSc', department='Imported Department',
               position='Engineer', join_date='2020-01-01', base_salary='2,600', division='Imported Division',
               unit='Imported Unit', team='Imported Team')
    row.update(overrides); return row


def test_desktop_onboarding_forward_managers_history_and_atomic_references(jobs):
    client, factory = jobs
    rows = [onboarding(employee_id='staff-child', manager_employee_id='STAFF-BOSS', commendation_months=3,
                       active_sanction_months=2, sanction_type='Written Warning', latest_performance_score=50,
                       goal_score=100, competency_score=80, conduct_score=70, teamwork_score=60),
            onboarding(employee_id='staff-boss', work_email='boss@example.test')]
    preview = client.post('/api/imports/preview', json={'csv_text':csv_text(rows)})
    assert preview.status_code == 200 and preview.json()['valid'] == 2, preview.text
    job = submit(client,rows).json()['id']
    imports.run_job(OrganizationContext(1,1,'admin'),job,factory)
    result = client.get('/api/imports/'+job).json()
    assert result['state']=='completed' and [row['row'] for row in result['results']]==[1,2]
    with factory() as s:
        child = s.query(Employee).filter_by(organization_id=1,employee_id='STAFF-CHILD').one()
        boss = s.query(Employee).filter_by(organization_id=1,employee_id='STAFF-BOSS').one()
        assert child.reports_to_id==boss.id
        unit=s.get(OrgUnit,child.org_unit_id);assert unit.unit_type=='team' and unit.name=='Imported Team'
        assert s.get(OrgUnit,unit.parent_id).unit_type=='unit'
        assert s.query(OrgUnit).filter_by(organization_id=1,unit_type='organization').count()==1
        assert s.query(Commendation).filter_by(organization_id=1).one().months_impact==-3
        assert s.query(CommendationEmployee).one().employee_id==child.id
        assert s.query(Sanction).filter_by(organization_id=1).one().delay_months==2
        from src.database.connection import calculate_performance_rubric_score
        assert s.query(PerformanceScore).filter_by(employee_id=child.id).one().score==calculate_performance_rubric_score(goal_score=100,competency_score=80,conduct_score=70,teamwork_score=60)
        assert s.query(AuditLog).filter_by(organization_id=1,action='import.performance').count()==1
    again=submit(client,[onboarding(employee_id='STAFF-CHILD')]).json()['id']
    imports.run_job(OrganizationContext(1,1,'admin'),again,factory)
    assert client.get('/api/imports/'+again).json()['failed']==1


def test_cycles_missing_conflicting_and_foreign_managers_are_row_errors(jobs):
    client, factory=jobs
    rows=[onboarding(employee_id='A',manager_employee_id='B'),onboarding(employee_id='B',manager_employee_id='A'),
          onboarding(employee_id='C',manager_employee_id='missing'),onboarding(employee_id='D',reports_to_id=20)]
    preview=client.post('/api/imports/preview',json={'csv_text':csv_text(rows)})
    assert preview.json()['valid']==0
    job=submit(client,rows).json()['id'];imports.run_job(OrganizationContext(1,1,'admin'),job,factory)
    detail=client.get('/api/imports/'+job).json()
    assert detail['failed']==4 and detail['succeeded']==0
    with factory() as s:assert s.query(Employee).filter_by(organization_id=1).count()==0


def test_history_failure_rolls_back_employee_hierarchy_audit_and_checkpoint(jobs,monkeypatch):
    client,factory=jobs
    job=submit(client,[onboarding(commendation_months=3)]).json()['id']
    original=imports.import_history
    def fail(*args):
        original(*args)
        raise RuntimeError('Synthetic crash after history writes')
    monkeypatch.setattr(imports,'import_history',fail)
    imports.run_job(OrganizationContext(1,1,'admin'),job,factory)
    with factory() as s:
        assert s.get(ImportJob,job).state=='interrupted' and s.get(ImportJob,job).processed==0
        assert s.query(Employee).filter_by(organization_id=1).count()==0
        assert s.query(OrgUnit).filter_by(organization_id=1).count()==1  # only original fixture
        assert s.query(Commendation).count()==0 and s.query(AuditLog).count()==0
    monkeypatch.setattr(imports,'import_history',original)
    client.post('/api/imports/'+job+'/resume')
    imports.run_job(OrganizationContext(1,1,'admin'),job,factory)
    assert client.get('/api/imports/'+job).json()['succeeded']==1


def test_cancel_after_checkpoint_purge_paging_and_foreign_denial(jobs):
    client,factory=jobs;context=OrganizationContext(1,1,'admin')
    job=submit(client,[onboarding(),onboarding()]).json()['id']
    with factory() as s:assert imports.process_one(s,context,job)
    assert client.post('/api/imports/'+job+'/purge').status_code==409
    response=client.post('/api/imports/'+job+'/cancel')
    assert response.status_code==200 and response.json()['state']=='cancelled'
    imports.run_job(context,job,factory)
    with factory() as s:
        assert s.get(ImportJob,job).processed==1 and s.get(ImportJob,job).rows_json=='[]'
        assert s.query(Employee).filter_by(organization_id=1).count()==1
        assert s.query(AuditLog).filter_by(action='import.cancel').count()==1
    assert client.get('/api/imports/'+job+'/results').status_code==200
    assert client.post('/api/imports/'+job+'/resume').status_code==409
    assert client.post('/api/imports/'+job+'/purge').json()['state']=='purged'
    assert client.get('/api/imports/'+job).json()['results']==[]
    client.app.dependency_overrides[get_organization_context]=lambda:OrganizationContext(2,2,'admin')
    for path in ('/cancel','/purge'):
        assert client.post('/api/imports/'+job+path).status_code==404
    assert client.get('/api/imports/'+job+'/results').status_code==404
    assert client.get('/api/imports?page=2&page_size=1').json()['items']==[]


def test_dispatcher_recovers_stale_jobs_expires_uploads_and_purges_only_old_payloads(jobs):
    client,factory=jobs
    recover=submit(client,[onboarding()]).json()['id']
    expire=submit(client,[onboarding()]).json()['id']
    purge=submit(client,[onboarding()]).json()['id']
    with factory() as s:
        s.get(ImportJob,recover).state='running';s.get(ImportJob,recover).updated_at=utc_now()-timedelta(seconds=61)
        s.get(ImportJob,expire).updated_at=utc_now()-timedelta(days=8)
        item=s.get(ImportJob,purge);item.state='completed';item.rows_json='[]';item.results_json='[{"row":1,"status":"invalid","errors":["old"]}]';item.updated_at=utc_now()-timedelta(days=31)
        s.commit()
    queued=[]
    assert dispatch_once(factory,lambda context,job:queued.append((context,job)) or True)==1
    assert queued[0][1]==recover
    imports.run_job(queued[0][0],recover,factory)
    with factory() as s:
        assert s.get(ImportJob,recover).state=='completed'
        assert s.get(ImportJob,expire).state=='expired' and s.get(ImportJob,expire).rows_json=='[]'
        assert s.get(ImportJob,purge).state=='purged' and s.get(ImportJob,purge).results_json=='[]'
        assert s.query(AuditLog).filter_by(action='import.expire').one().performed_by_id is None


def workbook(rows):
    headers=list(rows[0]);data=xlsx_template(headers);stream=BytesIO()
    def letters(index):
        output=''
        while index:index,digit=divmod(index-1,26);output=chr(65+digit)+output
        return output
    from xml.sax.saxutils import escape
    with ZipFile(BytesIO(data)) as original,ZipFile(stream,'w',ZIP_DEFLATED) as out:
        for name in original.namelist():
            content=original.read(name)
            if name.endswith('sheet1.xml'):
                body=''
                for r,row in enumerate([dict(zip(headers,headers)),*rows],1):
                    cells=''.join(f'<c r="{letters(c)}{r}" t="inlineStr"><is><t>{escape(str(row.get(key,"")))}</t></is></c>' for c,key in enumerate(headers,1))
                    body+=f'<row r="{r}">{cells}</row>'
                content=('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+body+'</sheetData></worksheet>').encode()
            out.writestr(name,content)
    return stream.getvalue()


def test_xlsx_upload_aliases_templates_and_archive_safety(jobs):
    client,factory=jobs
    row=onboarding();row['First Name']=row.pop('first_name')
    content=workbook([row])
    body={'xlsx_base64':base64.b64encode(content).decode()}
    assert client.post('/api/imports/preview',json=body).json()['valid']==1
    body['idempotency_key']=str(uuid4())
    response=client.post('/api/imports',json=body);assert response.status_code==202
    imports.run_job(OrganizationContext(1,1,'admin'),response.json()['id'],factory)
    assert client.get('/api/imports/'+response.json()['id']).json()['succeeded']==1
    assert client.get('/api/imports/template?format=xlsx').content.startswith(b'PK')
    assert client.post('/api/imports/preview',json={'xlsx_base64':'not-base64'}).status_code==422
    assert client.post('/api/imports/preview',json={'xlsx_base64':base64.b64encode(b'badzip').decode()}).status_code==422
    assert client.post('/api/imports/preview',json={'csv_text':'x','xlsx_base64':'x'}).status_code==422
    malicious=BytesIO()
    with ZipFile(malicious,'w',ZIP_DEFLATED) as archive:archive.writestr('bomb','a'*8_000_001)
    with pytest.raises(Exception):parse_xlsx(malicious.getvalue())


def test_preview_500_rows_uses_bounded_queries(jobs):
    client,factory=jobs;statements=[]
    def count(*args): statements.append(args[2])
    event.listen(factory.kw['bind'],'before_cursor_execute',count)
    try:
        result=client.post('/api/imports/preview',json={'csv_text':csv_text([onboarding() for _ in range(500)])})
        assert result.status_code==200 and result.json()['valid']==500
        assert len([sql for sql in statements if sql.lstrip().upper().startswith('SELECT')]) <= 3
    finally:event.remove(factory.kw['bind'],'before_cursor_execute',count)


def test_existing_ambiguous_manager_is_rejected_and_custom_refs_advance_counter(jobs):
    client, factory = jobs
    from tests.test_employees import employee_payload
    first = client.post('/api/employees', json=employee_payload(work_email='boss@example.test')).json()
    second = client.post('/api/employees', json=employee_payload(work_email='other@example.test')).json()
    with factory() as s:
        s.get(Employee, second['id']).work_email = 'BOSS@example.test'
        s.commit()
    rows = [onboarding(manager_work_email='boss@example.test')]
    assert client.post('/api/imports/preview', json={'csv_text':csv_text(rows)}).json()['valid'] == 0
    job = submit(client, rows).json()['id']; imports.run_job(OrganizationContext(1,1,'admin'),job,factory)
    result = client.get('/api/imports/'+job).json()
    assert result['failed'] == 1 and 'ambiguous' in result['results'][0]['errors'][0]
    job = submit(client, [onboarding(employee_id='EMP-9999'), onboarding()]).json()['id']
    imports.run_job(OrganizationContext(1,1,'admin'),job,factory)
    result = client.get('/api/imports/'+job).json()
    assert result['succeeded'] == 2
    assert [row['employee_reference'] for row in result['results']] == ['EMP-9999', 'EMP-10000']


def test_xlsx_rejects_utf16_entities_and_duplicate_cells_and_reads_cached_dates(jobs):
    client, _ = jobs
    original = workbook([onboarding()])
    def modified(name, transform):
        out = BytesIO()
        with ZipFile(BytesIO(original)) as source, ZipFile(out, 'w', ZIP_DEFLATED) as dest:
            for path in source.namelist():
                data = source.read(path)
                dest.writestr(path, transform(data) if path == name else data)
        return out.getvalue()
    malicious = '<?xml version="1.0" encoding="utf-16"?><!DOCTYPE workbook [<!ENTITY x "private">]><workbook>&x;</workbook>'.encode('utf-16')
    for content in (modified('xl/workbook.xml', lambda _: malicious),
                    modified('xl/worksheets/sheet1.xml', lambda data:data.replace(b'r="B1"', b'r="A1"'))):
        response = client.post('/api/imports/preview', json={'xlsx_base64':base64.b64encode(content).decode()})
        assert response.status_code == 422
    # Excel numeric date, including a cached formula result: never evaluate formulas.
    content = modified('xl/worksheets/sheet1.xml', lambda data:data.replace(
        b'<c r="F2" t="inlineStr"><is><t>2020-01-01</t></is></c>', b'<c r="F2"><f>43831</f><v>43831</v></c>'))
    assert parse_xlsx(content)[0]['join_date'] == '2020-01-01'


def test_worker_revalidates_auth_link_before_each_row(jobs, monkeypatch):
    from types import SimpleNamespace
    from src.database.models import SystemUser
    client, factory = jobs
    job = submit(client, [onboarding(), onboarding()]).json()['id']
    context = OrganizationContext(1, 1, 'admin', str(uuid4()))
    with factory() as s:
        s.get(SystemUser, 1).auth_user_id = context.auth_user_id; s.commit()
    monkeypatch.setattr(imports, 'get_settings', lambda:SimpleNamespace(auth_mode='supabase'))
    with factory() as s: assert imports.process_one(s, context, job)
    with factory() as s:
        s.get(SystemUser, 1).auth_user_id = None; s.commit()
    with factory() as s: assert not imports.process_one(s, context, job)
    with factory() as s:
        assert s.get(ImportJob, job).state == 'interrupted'
        assert s.get(ImportJob, job).processed == 1
        assert s.query(Employee).filter_by(organization_id=1).count() == 1
