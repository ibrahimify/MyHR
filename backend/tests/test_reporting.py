"""Reporting isolation, filter semantics and export authorization."""
from datetime import datetime
from io import BytesIO
from pypdf import PdfReader
from tests.test_employees import api, employee_payload
from app.context import OrganizationContext, get_organization_context
from src.database.models import AuditLog, Employee, OrgUnit


def test_dashboard_and_yearly_exports_hide_foreign_records(api):
    client, factory = api
    response = client.post('/api/employees', json=employee_payload(first_name='OwnSynthetic', join_date='2024-02-01'))
    assert response.status_code == 201
    with factory() as session:
        session.add(AuditLog(organization_id=1, action='synthetic.own', description='OwnAudit', performed_at=datetime(2024, 4, 1)))
        session.add(AuditLog(organization_id=2, action='synthetic.foreign', description='ForeignSecret', performed_at=datetime(2024, 4, 1)))
        session.commit()
    dash = client.get('/api/dashboard')
    assert dash.status_code == 200
    assert dash.json()['total_employees'] == 1
    assert 'Other Tenant' not in str(dash.json()) and 'ForeignSecret' not in str(dash.json())
    report = client.get('/api/reports/yearly?year=2024')
    assert report.status_code == 200, report.text
    assert 'ForeignSecret' not in report.text and 'OwnAudit' in report.text
    assert client.get('/api/reports/yearly?year=2024&org_unit_id=2').status_code == 422
    for fmt in ('csv', 'pdf'):
        result = client.get(f'/api/reports/yearly?year=2024&format={fmt}')
        assert result.status_code == 200
        assert result.headers['cache-control'] == 'no-store'
        if fmt == 'pdf':
            text = ''.join(page.extract_text() for page in PdfReader(BytesIO(result.content)).pages)
            assert 'ForeignSecret' not in text and 'OwnAudit' in text
        else:
            assert b'ForeignSecret' not in result.content and b'OwnAudit' in result.content
    with factory() as session:
        exports = session.query(AuditLog).filter_by(organization_id=1, action='settings.export_yearly_report').all()
        assert len(exports) == 2
        assert all('"year": 2024' in entry.after_value for entry in exports)


def test_filtered_level_counts_and_report_permission(api):
    client, factory = api
    client.post('/api/employees', json=employee_payload(first_name='Active', status='active'))
    client.post('/api/employees', json=employee_payload(first_name='Inactive', status='inactive'))
    result = client.get('/api/reports/yearly?year=2024&status=active')
    assert result.status_code == 200
    assert next(row for row in result.json()['level_rows'] if row[0] == 'L7')[2] == '1'
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, 'hr_officer')
    assert client.get('/api/dashboard').status_code == 200
    assert client.get('/api/reports/options').status_code == 403
    assert client.get('/api/reports/yearly?year=2024&format=pdf').status_code == 403


def test_csv_cells_neutralize_spreadsheet_formulas(api):
    client, factory = api
    with factory() as session:
        session.add(OrgUnit(organization_id=1, name='=HYPERLINK("https://example.test")', unit_type='department'))
        session.commit()
    result = client.get('/api/reports/yearly?year=2024&format=csv')
    assert result.status_code == 200
    # The company or audit descriptions may also contain untrusted text.
    from src.services.web_reporting_service import csv_export
    data = client.get('/api/reports/yearly?year=2024').json()
    data['audit_rows'] = [['test', '1', '=HYPERLINK("https://example.test")']]
    assert b"'=HYPERLINK" in csv_export(data)


def test_pdf_embeds_multilingual_fonts_and_keeps_untrusted_text_literal(api):
    client, _ = api
    from src.services.audit_pdf import visual_line, visible_text
    from src.services.web_reporting_service import pdf_export

    data = client.get('/api/reports/yearly?year=2024').json()
    data['company'] = 'Latin Árv íz 中文 مرحبا'
    data['filter_summary'] = '<b>literal & safe</b> 😀'
    data['department_rows'] = [['日本語 中文', '1', '1', '100']]
    data['audit_rows'] = [['العربية', '1', '<img src="https://invalid.test/x"/>']]
    reader = PdfReader(BytesIO(pdf_export(data)))
    text = ''.join(page.extract_text() for page in reader.pages).replace('\n', '')
    for expected in ('Latin', 'Árv', '中文', '日本語', '<b>literal & safe</b>',
                     '[U+1F600]', '<img src="https://invalid.test/x"/>'):
        assert expected in text
    assert all('/Annots' not in page for page in reader.pages)
    # Arabic is shaped and represented in the PDF, rather than replaced by boxes.
    for char in visual_line(visible_text('مرحبا')):
        assert char in text
    fonts = [font.get_object() for page in reader.pages
             for font in page['/Resources']['/Font'].get_object().values()]
    embedded = [font for font in fonts if font.get('/FontDescriptor')
                and font['/FontDescriptor'].get_object().get('/FontFile2')]
    assert len(embedded) >= 3
