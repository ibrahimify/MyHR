"""The chart spans review periods independently of editable history pages."""
from datetime import datetime, timedelta

from app.context import OrganizationContext, get_organization_context
from src.database.models import PerformanceScore
from tests.test_employees import api, employee_payload  # noqa: F401 - shared isolated API fixture


def test_trend_all_periods_are_chronological_minimal_and_tenant_scoped(api):
    client, factory = api
    employee_id = client.post('/api/employees', json=employee_payload()).json()['id']
    start = datetime(2023, 1, 1)
    with factory() as session:
        # Insert newest first so neither insertion order nor page one can pass.
        session.add_all([
            PerformanceScore(organization_id=1, employee_id=employee_id, evaluator_id=1,
                score=40+i, max_score=80, review_type='annual', review_period=str(2020+i),
                evaluation_date=start+timedelta(days=i), notes='Do not expose chart notes')
            for i in reversed(range(30))
        ])
        session.add(PerformanceScore(organization_id=1, employee_id=employee_id,
            evaluator_id=1, score=75, max_score=100, review_type='legacy', review_period=None))
        session.add(PerformanceScore(organization_id=2, employee_id=employee_id,
            evaluator_id=2, score=1, max_score=100, review_type='annual', review_period='foreign'))
        session.commit()
    url = f'/api/employees/{employee_id}/performance'
    assert len(client.get(url).json()['items']) == 25
    response = client.get(url+'/trend')
    assert response.status_code == 200, response.text
    points = response.json()
    assert len(points) == 30
    assert [point['review_period'] for point in points] == [str(2020+i) for i in range(30)]
    assert [point['percentage'] for point in points] == [round((40+i)/80*100,2) for i in range(30)]
    assert all(set(point) == {'id','evaluation_date','review_type','review_period','percentage'} for point in points)
    assert client.get('/api/employees/20/performance/trend').status_code == 404
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1,1,'hr_officer')
    assert client.get(url+'/trend').json() == points


def test_trend_omits_blank_legacy_periods_without_hiding_history(api):
    client, factory = api
    employee_id = client.post('/api/employees', json=employee_payload()).json()['id']
    with factory() as session:
        session.add_all([PerformanceScore(organization_id=1, employee_id=employee_id,
            evaluator_id=1, score=80, max_score=100, review_type='legacy', review_period=period)
            for period in (None, '')])
        session.commit()
    url=f'/api/employees/{employee_id}/performance'
    assert client.get(url).json()['total'] == 2
    assert client.get(url+'/trend').json() == []
