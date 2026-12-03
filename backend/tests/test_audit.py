"""Audit boundary tests intentionally run without PostgreSQL RLS."""
import json
import pytest
from datetime import datetime, timedelta
from io import BytesIO

from pypdf import PdfReader
from tests.test_employees import api
from app.context import OrganizationContext, get_organization_context
from src.database.models import AuditLog
from src.services.audit_service import snapshot
from src.core.i18n import TRANSLATIONS


@pytest.mark.parametrize('language', ['en', 'hu', 'ar'])
def test_localized_audit_exports_preserve_codes_redaction_and_role_boundary(api, language):
    client, factory = api
    seed(factory)
    csv = client.get(f'/api/audit/export?search=unsafe&language={language}')
    assert csv.status_code == 200
    assert TRANSLATIONS[language]['timestamp'] in csv.content.decode('utf-8-sig').splitlines()[0]
    assert 'promotion_rule.update' in csv.text
    assert 'SECRET' not in csv.text and 'FOREIGN-SECRET' not in csv.text
    pdf = client.get(f'/api/audit/export?search=unsafe&format=pdf&language={language}')
    assert pdf.status_code == 200
    text = ''.join(p.extract_text() for p in PdfReader(BytesIO(pdf.content)).pages)
    from src.services.audit_pdf import visual_line
    assert all(char in text for char in visual_line(TRANSLATIONS[language]['export_audit_title']))
    assert 'promotion_rule.update' in text and 'SECRET' not in text
    assert client.get('/api/audit/export?language=invalid').status_code == 422
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, 'hr_officer')
    assert client.get(f'/api/audit/export?language={language}&format=pdf').status_code == 403


def seed(factory):
    with factory() as session:
        own = AuditLog(organization_id=1, action="promotion_rule.update", performed_by_username="operator",
                       target_table="promotion_rule", target_id=21, description='=HYPERLINK("unsafe") <script>attack</script>',
                       before_value=json.dumps({"password_hash": "SECRET", "nested": [{"access_token": "SECRET"}]}),
                       after_value=json.dumps({"months": 24}))
        foreign = AuditLog(organization_id=2, action="employee.update", description="FOREIGN-SECRET",
                           before_value='{"salary": 999}')
        session.add_all([own, foreign]); session.flush()
        ids = own.id, foreign.id
        session.commit()
        return ids


def test_audit_scope_filters_details_and_exports(api):
    client, factory = api
    own, foreign = seed(factory)
    response = client.get('/api/audit')
    assert response.status_code == 200 and response.json()['total'] == 1
    assert response.headers['cache-control'] == 'no-store'
    assert 'before' not in response.json()['items'][0]
    for params in ('category=promotion', 'actor=operator', 'target=promotion_rule', 'search=unsafe', 'date_range=today'):
        result = client.get('/api/audit?'+params)
        assert result.status_code == 200 and result.json()['total'] == 1
    assert client.get('/api/audit?search=FOREIGN-SECRET').json()['total'] == 0
    assert client.get('/api/audit?category=other').json()['total'] == 0
    assert client.get('/api/audit?search=%').json()['total'] == 0
    assert client.get(f'/api/audit/{foreign}').status_code == 404
    detail = client.get(f'/api/audit/{own}').json()
    assert detail['before']['password_hash'] == '[Redacted]'
    assert detail['before']['nested'][0]['access_token'] == '[Redacted]'
    assert 'SECRET' not in json.dumps(detail)
    for fmt in ('csv', 'pdf'):
        response = client.get(f'/api/audit/export?search=unsafe&format={fmt}')
        assert response.status_code == 200, response.text[:100]
        content = response.text if fmt == 'csv' else ''.join(p.extract_text() for p in PdfReader(BytesIO(response.content)).pages)
        assert 'FOREIGN-SECRET' not in content and 'SECRET' not in content
        assert '[Redacted]' in content and 'promotion_rule.update' in content
        if fmt == 'csv':
            assert "'=HYPERLINK" in content
    with factory() as session:
        exports = session.query(AuditLog).filter(AuditLog.action.in_(['audit.export', 'audit.export_pdf'])).all()
        assert len(exports) == 2 and all(x.organization_id == 1 for x in exports)


def test_audit_paging_dates_permission_and_validation(api):
    client, factory = api
    own, foreign = seed(factory)
    with factory() as session:
        session.add_all([AuditLog(organization_id=1, action='employee.update', description=str(i)) for i in range(3)])
        session.add(AuditLog(organization_id=1, action='future', performed_at=datetime.utcnow()+timedelta(days=2)))
        session.commit()
    first = client.get('/api/audit?page_size=2').json()
    second = client.get('/api/audit?page_size=2&page=2').json()
    assert first['total'] == 4 and len(second['items']) == 2
    assert not set(x['id'] for x in first['items']) & set(x['id'] for x in second['items'])
    for query in ('page=0', 'page_size=101', 'category=invalid', 'start=2025-01-02&end=2025-01-01', 'end=9999-12-31'):
        assert client.get('/api/audit?'+query).status_code == 422
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, 'hr_officer')
    for path in ('/api/audit', f'/api/audit/{own}', '/api/audit/export?format=csv', '/api/audit/export?format=pdf'):
        assert client.get(path).status_code == 403
    assert snapshot('password=SECRET') == '[Legacy snapshot withheld]'
    assert snapshot('"SECRET"') == '[Legacy snapshot withheld]'


def test_export_includes_more_than_2000_and_records_exact_count(api):
    client, factory = api
    with factory() as session:
        session.add_all([AuditLog(organization_id=1, action='employee.create') for _ in range(2001)])
        session.commit()
    response = client.get('/api/audit/export')
    assert response.status_code == 200
    import csv
    from io import StringIO
    assert len(list(csv.reader(StringIO(response.content.decode('utf-8-sig'))))) == 2002
    with factory() as session:
        record = session.query(AuditLog).filter_by(action='audit.export').one()
        assert json.loads(record.after_value)['count'] == 2001


def test_metadata_and_unicode_export_are_scoped_and_literal(api, tmp_path):
    client, factory = api
    seed(factory)
    with factory() as session:
        session.add(AuditLog(organization_id=1, action='employee.update', performed_by_name='Name only',
            description='Árvíztűrő Ελληνικά Кириллица 中文 日本語 한국어 مرحبا بالعالم <b>literal</b> 😀',
            after_value=json.dumps({'api_key':'SECRET','employee':'中文'})))
        session.commit()
    meta = client.get('/api/audit/metadata').json()
    assert meta['total'] == 2 and 'Name only' in meta['actors']
    assert 'FOREIGN' not in json.dumps(meta)
    assert client.get('/api/audit?actor=Name%20only').json()['total'] == 1
    response = client.get('/api/audit/export?actor=Name%20only&format=pdf')
    assert response.status_code == 200
    content = ''.join(p.extract_text() for p in PdfReader(BytesIO(response.content)).pages)
    for text in ('Árvíztűrő', 'Ελληνικά', 'Кириллица', '中文', '日本語', '한국어', 'literal</b>', '[U+1F600]', '[Redacted]'):
        assert text in content.replace('\n', '')
    assert 'SECRET' not in content
    from src.services.audit_pdf import visible_text, visual_line, font_for
    assert all(font_for(c) for c in visual_line(visible_text('مرحبا بالعالم')))
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, 'hr_officer')
    assert client.get('/api/audit/metadata').status_code == 403


def test_tenant_time_index_supports_paging_and_large_export(api):
    client, factory = api
    from sqlalchemy import text
    from src.core.time import utc_now
    now = utc_now()
    with factory() as session:
        session.bulk_insert_mappings(AuditLog, [dict(organization_id=1 if i%2 else 2, action='employee.update',
            description=f'SCALE-{i}', performed_at=now) for i in range(10000)])
        session.commit()
        plan = session.execute(text('EXPLAIN QUERY PLAN SELECT id FROM audit_log WHERE organization_id=1 AND performed_at <= CURRENT_TIMESTAMP ORDER BY performed_at DESC,id DESC LIMIT 50')).all()
        assert 'ix_audit_log_tenant_time' in str(plan)
    assert client.get('/api/audit?search=SCALE-').json()['total'] == 5000
    content = client.get('/api/audit/export?search=SCALE-').text
    assert 'SCALE-9999' in content and 'SCALE-9998' not in content
