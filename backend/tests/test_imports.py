"""Durable job atomicity, retry, partial failure and isolation without RLS."""
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from uuid import uuid4

import pytest
from app.context import OrganizationContext, get_organization_context
from app import imports
from src.database.models import AuditLog, Employee, ImportJob, SystemUser
from tests.test_employees import api, employee_payload


def csv_text(rows):
    output = StringIO()
    fields = list(dict.fromkeys(key for row in rows for key in row))
    writer = csv.DictWriter(output, fields); writer.writeheader(); writer.writerows(rows)
    return output.getvalue()


@pytest.fixture()
def jobs(api, monkeypatch):
    monkeypatch.setattr('app.routers.imports.schedule', lambda *args: False)
    return api


def submit(client, rows, key=None):
    return client.post('/api/imports', json={'csv_text': csv_text(rows), 'idempotency_key': key or str(uuid4())})


def test_async_job_partial_results_and_idempotency(jobs):
    client, factory = jobs
    key = str(uuid4())
    rows = [employee_payload(work_email='own@example.test'), employee_payload(work_email='OWN@example.test'),
            employee_payload(title_id=2), employee_payload(org_unit_id=2), employee_payload(base_salary='NaN'),
            employee_payload(first_name='Grace', work_email='second@example.test')]
    response = submit(client, rows, key)
    assert response.status_code == 202 and response.json()['state'] == 'queued'
    job_id = response.json()['id']
    assert response.headers['location'] == '/api/imports/'+job_id
    assert submit(client, rows, key).json()['id'] == job_id
    assert submit(client, [employee_payload(first_name='Changed')], key).status_code == 409
    imports.run_job(OrganizationContext(1, 1, 'admin'), job_id, factory)
    detail = client.get('/api/imports/'+job_id).json()
    assert detail['state'] == 'completed_with_errors'
    assert detail['processed'] == 6 and detail['succeeded'] == 2 and detail['failed'] == 4
    assert [x['row'] for x in detail['results']] == list(range(1, 7))
    assert all('errors' in row for row in detail['results'])
    for language, header in [('en', 'Employee reference'), ('hu', 'Munkavállalói hivatkozás'), ('ar', 'مرجع الموظف')]:
        exported = client.get(f'/api/imports/{job_id}/results?language={language}')
        assert exported.status_code == 200
        assert header in exported.content.decode('utf-8-sig').splitlines()[0]
        assert len(list(csv.reader(StringIO(exported.content.decode('utf-8-sig'))))) == 7
    assert client.get(f'/api/imports/{job_id}/results?language=invalid').status_code == 422
    with factory() as s:
        assert s.query(Employee).filter_by(organization_id=1).count() == 2
        assert s.query(AuditLog).filter_by(organization_id=1, action='employee.create').count() == 2
        summary = s.query(AuditLog).filter_by(action='import.bulk_employees').one()
        assert json.loads(summary.after_value)['job_id'] == job_id
        assert s.get(ImportJob, job_id).rows_json == '[]'
    imports.run_job(OrganizationContext(1, 1, 'admin'), job_id, factory)
    assert client.post('/api/imports/'+job_id+'/resume').status_code == 409
    with factory() as s:
        assert s.query(AuditLog).filter_by(action='import.bulk_employees').count() == 1


def test_foreign_jobs_relationships_and_hr_denied(jobs):
    client, factory = jobs
    foreign = str(uuid4())
    with factory() as s:
        s.add(ImportJob(id=foreign, organization_id=2, actor_id=1, idempotency_key=str(uuid4()), request_digest='a'*64,
                        total=1, rows_json='[]', state='queued'))
        s.commit()
    assert foreign not in client.get('/api/imports').text
    assert client.get('/api/imports/'+foreign).status_code == 404
    assert client.post('/api/imports/'+foreign+'/resume').status_code == 404
    own = client.post('/api/employees', json=employee_payload(work_email='manager@example.test')).json()
    # Existing foreign employee is intentionally invisible to the import service.
    with factory() as s:
        foreign_employee = s.query(Employee).filter_by(organization_id=2).first()
        foreign_id = foreign_employee.id if foreign_employee else None
    if foreign_id:
        preview = client.post('/api/imports/preview', json={'csv_text':csv_text([employee_payload(reports_to_id=foreign_id)])})
        assert preview.json()['valid'] == 0
    preview = client.post('/api/imports/preview', json={'csv_text':csv_text([employee_payload(title_id=2), employee_payload(org_unit_id=2)])})
    assert preview.status_code == 200 and preview.json()['valid'] == 0
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, 'hr_officer')
    for method, path, body in [('get','/api/imports',None),('get','/api/imports/template',None),
                               ('get','/api/imports/'+foreign,None),('post','/api/imports/'+foreign+'/resume',None),
                               ('post','/api/imports/preview',{'csv_text':csv_text([employee_payload()])}),
                               ('post','/api/imports',{'csv_text':csv_text([employee_payload()]),'idempotency_key':str(uuid4())})]:
        assert getattr(client, method)(path, **({'json':body} if body else {})).status_code == 403


def test_interrupted_retry_keeps_committed_rows_and_rolls_back_uncheckpointed_employee(jobs, monkeypatch):
    client, factory = jobs
    response = submit(client, [employee_payload(work_email='first@example.test'), employee_payload(work_email='second@example.test')])
    job_id = response.json()['id']; context = OrganizationContext(1, 1, 'admin')
    # First row commits. A crash after the second employee's SAVEPOINT must roll it back.
    with factory() as s:
        assert imports.process_one(s, context, job_id)
    original = imports.log_action
    def crash(*args, **kwargs):
        raise RuntimeError('Synthetic interruption before summary/checkpoint commit')
    monkeypatch.setattr(imports, 'log_action', crash)
    imports.run_job(context, job_id, factory)
    detail = client.get('/api/imports/'+job_id).json()
    assert detail['state'] == 'interrupted' and detail['processed'] == 1 and detail['succeeded'] == 1
    with factory() as s:
        assert s.query(Employee).filter_by(organization_id=1).count() == 1
        assert s.query(AuditLog).filter_by(action='employee.create').count() == 1
    monkeypatch.setattr(imports, 'log_action', original)
    assert client.post('/api/imports/'+job_id+'/resume').status_code == 202
    imports.run_job(context, job_id, factory)
    detail = client.get('/api/imports/'+job_id).json()
    assert detail['state'] == 'completed' and detail['succeeded'] == 2
    with factory() as s:
        assert s.query(Employee).filter_by(organization_id=1).count() == 2
        assert s.query(AuditLog).filter_by(action='employee.create').count() == 2


def test_parser_validation_and_bounded_capacity(jobs):
    client, _ = jobs
    for content in ('first_name,first_name\nA,B', 'unknown\nA', 'first_name,last_name\n', 'a'*1_000_001):
        assert client.post('/api/imports/preview', json={'csv_text':content}).status_code == 422
    assert client.post('/api/imports/preview', json={'csv_text':csv_text([employee_payload()]*501)}).status_code == 422
    preview = client.post('/api/imports/preview', json={'csv_text':csv_text([employee_payload(),employee_payload(base_salary='inf'),employee_payload(join_date='2999-01-01')])})
    assert preview.json()['valid'] == 1
    for _ in range(3):assert submit(client,[employee_payload()]).status_code == 202
    assert submit(client,[employee_payload()]).status_code == 409


def test_deactivated_submitter_stops_processing(jobs):
    client, factory = jobs
    job_id = submit(client,[employee_payload()]).json()['id']
    with factory() as s:
        s.get(SystemUser,1).is_active=False;s.commit()
    imports.run_job(OrganizationContext(1,1,'admin'),job_id,factory)
    assert client.get('/api/imports/'+job_id).json()['state']=='interrupted'
    with factory() as s:assert s.query(Employee).filter_by(organization_id=1).count()==0


def test_duplicate_worker_delivery_does_not_repeat_committed_rows(jobs):
    client, factory = jobs
    job_id = submit(client, [employee_payload(work_email='delivery@example.test'), employee_payload(first_name='Second')]).json()['id']
    context = OrganizationContext(1, 1, 'admin')
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: imports.run_job(context, job_id, factory), range(2)))
    assert client.get('/api/imports/'+job_id).json()['succeeded'] == 2
    with factory() as s:
        assert s.query(Employee).filter_by(organization_id=1).count() == 2
        assert s.query(AuditLog).filter_by(action='import.bulk_employees').count() == 1


def test_shared_employee_writes_reject_case_insensitive_duplicate_email(jobs):
    client, _ = jobs
    first = client.post('/api/employees', json=employee_payload(work_email='NORMALIZE@example.test'))
    assert first.status_code == 201 and first.json()['work_email'] == 'normalize@example.test'
    second = client.post('/api/employees', json=employee_payload(first_name='Other', work_email='other@example.test'))
    assert second.status_code == 201
    assert client.post('/api/employees', json=employee_payload(work_email='normalize@example.test')).status_code == 409
    assert client.patch('/api/employees/'+str(second.json()['id']), json={'work_email':'NORMALIZE@example.test'}).status_code == 409
