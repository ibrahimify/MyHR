"""Progression approvals preserve tenant, review and transaction boundaries."""
import json
from datetime import datetime
from unittest.mock import patch
import pytest
from tests.test_employees import api, employee_payload
from src.database.models import Employee, Title, PromotionRule, PromotionHistory, SalaryIncrementHistory, AuditLog, Commendation, CommendationEmployee
from src.services.tenant_scope import tenant_scope


def setup(client, factory):
    eid = client.post('/api/employees', json=employee_payload(join_date='2020-01-01', base_salary=2000)).json()['id']
    with factory() as s:
        target = Title(organization_id=1, name='L6', label='Senior', degree_requirement='MSc', base_salary_min=2000, base_salary_max=4000, promotion_salary_increase_pct=10)
        s.add(target)
        s.flush()
        rule = PromotionRule(organization_id=1, from_title_id=1, to_title_id=target.id, base_months=36)
        s.add(rule)
        s.commit()
        rid = rule.id
    return eid, rid


def test_manual_promotion_and_increment_reset_and_audit(api):
    c, f = api
    eid, rid = setup(c, f)
    workspace = c.get('/api/progression').json()
    assert len(workspace['promotions']) == 1 and len(workspace['increments']) == 1
    quote = c.get(f'/api/progression/promotion/{eid}/preview').json()
    assert quote['salary_after'] == 2200 and quote['eligible']
    response = c.post(f'/api/progression/promotion/{eid}/approve', json={'revision': quote['revision']})
    assert response.status_code == 200, response.text
    assert c.post(f'/api/progression/promotion/{eid}/approve', json={'revision': quote['revision']}).status_code == 409
    quote = c.get(f'/api/progression/increment/{eid}/preview').json()
    assert quote['eligible']
    response = c.post(f'/api/progression/increment/{eid}/approve', json={'revision': quote['revision']})
    assert response.status_code == 200, response.text
    assert c.post(f'/api/progression/increment/{eid}/approve', json={'revision': quote['revision']}).status_code == 409
    with f() as s:
        assert s.query(PromotionHistory).filter_by(organization_id=1, employee_id=eid).count() == 1
        assert s.query(SalaryIncrementHistory).filter_by(organization_id=1, employee_id=eid).count() == 1
        for row in s.query(AuditLog).filter(AuditLog.action.in_(['promotion.approve', 'salary_increment.apply'])):
            assert row.organization_id == 1 and row.performed_by_id == 1 and row.performed_by_username
            assert json.loads(row.before_value) != json.loads(row.after_value)


def test_stale_review_foreign_denial_and_rule_edit(api):
    c, f = api
    eid, rid = setup(c, f)
    quote = c.get(f'/api/progression/promotion/{eid}/preview').json()
    changed = c.patch(f'/api/progression/rules/{rid}', json={'base_months': 240, 'salary_increase_pct': 12.5})
    assert changed.status_code == 200, changed.text
    assert changed.json()['base_months'] == 240
    assert c.patch(f'/api/progression/rules/{rid}', json={'base_months': 241, 'salary_increase_pct': 12.5}).status_code == 422
    assert c.post(f'/api/progression/promotion/{eid}/approve', json={'revision': quote['revision']}).status_code == 409
    for kind in ['promotion', 'increment']:
        assert c.get(f'/api/progression/{kind}/20/preview').status_code == 404
        assert c.post(f'/api/progression/{kind}/20/approve', json={'revision': quote['revision']}).status_code == 404
    assert c.patch('/api/progression/rules/9999', json={'base_months': 1, 'salary_increase_pct': 0}).status_code == 404
    assert c.post(f'/api/progression/promotion/{eid}/approve', json={'revision': quote['revision'], 'organization_id': 2}).status_code == 422


def test_foreign_award_cannot_influence_calculation_without_rls(api):
    c, f = api
    eid, rid = setup(c, f)
    with f() as s:
        bad = Commendation(organization_id=2, commendation_ref='foreign', title='Foreign', category=3, months_impact=-100, issued_by_id=2)
        s.add(bad)
        s.flush()
        s.add(CommendationEmployee(commendation_id=bad.id, employee_id=eid))
        s.commit()
    quote = c.get(f'/api/progression/promotion/{eid}/preview').json()
    assert quote['race']['commendation_reduction'] == 0
    assert all(row['employee_id'] != 20 for row in c.get('/api/progression').json()['promotions'])
    with f() as s:
        with tenant_scope(s, 1):
            assert s.query(Employee).filter_by(id=20).first() is None
        assert s.query(Employee).filter_by(id=20).first() is not None


def test_failed_audit_rolls_back_salary_and_history(api):
    c, f = api
    eid, rid = setup(c, f)
    quote = c.get(f'/api/progression/promotion/{eid}/preview').json()
    with patch('src.services.progression_service.log_action', side_effect=RuntimeError('Synthetic failure')):
        with pytest.raises(RuntimeError):
            c.post(f'/api/progression/promotion/{eid}/approve', json={'revision': quote['revision']})
    with f() as s:
        assert s.get(Employee, eid).title_id == 1 and s.get(Employee, eid).base_salary == 2000
        assert s.query(PromotionHistory).count() == 0


def test_not_due_and_inactive_rejected(api):
    c, f = api
    eid, rid = setup(c, f)
    with f() as s:
        employee = s.get(Employee, eid)
        employee.join_date = datetime.now()
        s.commit()
    quote = c.get(f'/api/progression/increment/{eid}/preview').json()
    assert not quote['eligible']
    assert c.post(f'/api/progression/increment/{eid}/approve', json={'revision': quote['revision']}).status_code == 409
    with f() as s:
        s.get(Employee, eid).status = 'inactive'
        s.commit()
    assert c.get(f'/api/progression/promotion/{eid}/preview').status_code == 409


def test_bulk_increments_report_individual_failures_and_reject_duplicates(api):
    c, f = api
    eid, rid = setup(c, f)
    quote = c.get(f'/api/progression/increment/{eid}/preview').json()
    item = dict(employee_id=eid, revision=quote['revision'])
    assert c.post('/api/progression/increments/approve-batch', json={'items': [item, item]}).status_code == 422
    response = c.post('/api/progression/increments/approve-batch', json={'items': [item, dict(employee_id=20, revision=quote['revision'])]})
    assert response.status_code == 200, response.text
    results = {row['employee_id']: row for row in response.json()['items']}
    assert results[eid]['success'] and results[20]['status'] == 404
    with f() as s:
        assert s.query(SalaryIncrementHistory).filter_by(employee_id=eid).count() == 1
        assert s.get(Employee, 20).base_salary == 2500


def test_salary_arithmetic_preserves_desktop_rounding_order(api):
    c, f = api
    eid, rid = setup(c, f)
    with f() as session:
        session.get(Employee, eid).base_salary = 1234.567
        session.commit()
    quote = c.get(f'/api/progression/promotion/{eid}/preview').json()
    assert quote['salary_before'] == 1234.567
    assert quote['salary_after'] == round(1234.567 * 1.1, 2)
