"""Audit boundary tests intentionally run without PostgreSQL RLS."""
import json
from datetime import datetime, timedelta
from io import BytesIO

from pypdf import PdfReader
from tests.test_employees import api
from app.context import OrganizationContext, get_organization_context
from src.database.models import AuditLog
from src.services.audit_service import snapshot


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


def test_export_rejects_overflow_instead_of_truncating(api):
    client, factory = api
    with factory() as session:
        session.add_all([AuditLog(organization_id=1, action='employee.create') for _ in range(2001)])
        session.commit()
    assert client.get('/api/audit/export').status_code == 422
    with factory() as session:
        assert session.query(AuditLog).filter_by(action='audit.export').count() == 0
