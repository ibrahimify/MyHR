"""Synthetic job isolation and lease fencing without reliance on RLS."""
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
import pytest
from app.context import OrganizationContext, get_organization_context
from app import synthetic_reviews as reviews
from src.core.time import utc_now
from src.database.models import Employee, SyntheticReviewJob, SystemUser
from tests.test_employees import api


@pytest.mark.parametrize('language,title', [('en', 'MyHR synthetic anomaly-review report'), ('hu', 'MyHR szintetikus anomáliajelentés'), ('ar', 'تقرير MyHR الاصطناعي لمراجعة الشذوذ')])
def test_export_localization_preserves_synthetic_identifiers_without_running_model(review_api, language, title):
    import json
    from io import BytesIO
    from pypdf import PdfReader
    from src.services.audit_pdf import visual_line
    client, factory = review_api
    identifier = client.post('/api/synthetic-reviews', json={'scenario_index': 0}).json()['id']
    data = dict(scenario=dict(scenario_id='SYNTH-ONLY', population='synthetic', mechanism='synthetic', rare_pattern='synthetic', dataset_seed=1, split_seed=2, model_seed=3),
                model_estimators=1, review_budget_fraction=.1, comparisons=[],
                queue=[dict(employee_id='SYNTH-REF-001', source='synthetic', employment_track='synthetic', reason_code='literal <b>safe</b>', anomaly_score=0, priority='synthetic')],
                truth_cases=[])
    with factory() as session:
        job = session.get(SyntheticReviewJob, identifier)
        job.state = 'completed'; job.result_json = json.dumps(data)
        session.commit()
    csv = client.get(f'/api/synthetic-reviews/{identifier}/export?language={language}')
    assert csv.status_code == 200 and title in csv.text
    assert 'SYNTH-REF-001' in csv.text and 'literal <b>safe</b>' in csv.text
    pdf = client.get(f'/api/synthetic-reviews/{identifier}/export?format=pdf&language={language}')
    assert pdf.status_code == 200
    reader = PdfReader(BytesIO(pdf.content))
    text = ''.join(page.extract_text() for page in reader.pages)
    assert all(char in text for char in visual_line(title))
    assert 'SYNTH-REF-001' in text and 'literal <b>safe</b>' in text
    assert all('/Annots' not in page for page in reader.pages)
    assert client.get(f'/api/synthetic-reviews/{identifier}/export?language=invalid').status_code == 422


@pytest.fixture()
def review_api(api, monkeypatch):
    monkeypatch.setenv('MYHR_AUTH_MODE','local')
    monkeypatch.setenv('MYHR_IMPORT_DISPATCHER_ENABLED','false')
    monkeypatch.setattr('app.routers.synthetic_reviews.start', lambda *args: None)
    client, factory = api
    monkeypatch.setattr(reviews, 'session_for', lambda context: factory())
    return client, factory


def test_scope_and_role_enforced_without_rls(review_api):
    client, factory = review_api
    with factory() as session:
        session.add(SyntheticReviewJob(id=str(uuid4()), organization_id=2, actor_id=2,
            scenario_index=1, state='completed', progress=100, stage='complete', result_json='{"private":"other tenant"}'))
        session.commit(); foreign = session.query(SyntheticReviewJob).filter_by(organization_id=2).one().id
    assert foreign not in client.get('/api/synthetic-reviews').text
    assert client.get('/api/synthetic-reviews/'+foreign).status_code == 404
    assert client.post('/api/synthetic-reviews/'+foreign+'/resume').status_code == 404
    assert client.post('/api/synthetic-reviews/'+foreign+'/purge').status_code == 404
    assert client.get('/api/synthetic-reviews/'+foreign+'/export').status_code == 404
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1,1,'hr_officer')
    assert client.get('/api/synthetic-reviews').status_code == 403
    assert client.post('/api/synthetic-reviews', json={'scenario_index':0}).status_code == 403


def test_retry_fences_stale_worker_and_purge(review_api):
    client, factory = review_api
    response = client.post('/api/synthetic-reviews', json={'scenario_index':0})
    assert response.status_code == 202
    identifier = response.json()['id']; context = OrganizationContext(1,1,'admin')
    with factory() as session:
        old_token, _ = reviews.claim(session, context, identifier)
    with factory() as session:
        with pytest.raises(HTTPException) as exc: reviews.claim(session, context, identifier)
        assert exc.value.status_code == 409
    with factory() as session:
        item = session.get(SyntheticReviewJob, identifier); item.updated_at = utc_now()-timedelta(minutes=11); session.commit()
    with factory() as session:
        new_token, _ = reviews.claim(session, context, identifier)
    assert old_token != new_token
    assert not reviews.update_worker(context, identifier, old_token, progress=50, stage='model')
    assert reviews.update_worker(context, identifier, new_token, progress=50, stage='model')
    with factory() as session:
        assert session.query(Employee).count() == 1  # foreign fixture unchanged
    assert client.post('/api/synthetic-reviews/'+identifier+'/purge').status_code == 200
    assert not reviews.update_worker(context, identifier, new_token, progress=75, stage='model')
    assert client.get('/api/synthetic-reviews/'+identifier).status_code == 404


def test_invalid_scenario_and_disabled_actor(review_api):
    client, factory = review_api
    assert client.post('/api/synthetic-reviews', json={'scenario_index':3}).status_code == 422
    assert client.post('/api/synthetic-reviews', json={'scenario_index':0, 'employee_ids':[20]}).status_code == 422
    identifier = client.post('/api/synthetic-reviews',json={'scenario_index':1}).json()['id']
    context = OrganizationContext(1,1,'admin')
    with factory() as session: token, _ = reviews.claim(session, context, identifier)
    with factory() as session:
        session.get(SystemUser,1).is_active=False; session.commit()
    assert not reviews.update_worker(context, identifier, token, progress=8, stage='generate')
    with factory() as session: assert session.get(SyntheticReviewJob, identifier).state == 'failed'

def test_real_pipeline_runs_async_with_only_synthetic_data(tmp_path, monkeypatch):
    import time
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.context import get_authorized_session
    from app.main import create_app
    from src.database.models import Base, Organization
    monkeypatch.setenv('MYHR_AUTH_MODE','local')
    monkeypatch.setenv('MYHR_IMPORT_DISPATCHER_ENABLED','false')
    engine = create_engine(f"sqlite:///{(tmp_path / 'review.sqlite').as_posix()}", connect_args={'check_same_thread':False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add(Organization(id=1,name='Synthetic',slug='synthetic'))
        session.add(SystemUser(id=1,organization_id=1,username='admin',password_hash='unused',role='admin',full_name='Admin',is_active=True))
        session.commit()
    app = create_app()
    def authorized():
        with factory() as session: yield session
    app.dependency_overrides[get_authorized_session] = authorized
    app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1,1,'admin')
    monkeypatch.setattr(reviews, 'session_for', lambda context: factory())
    with TestClient(app) as client:
        response = client.post('/api/synthetic-reviews', json={'scenario_index':0})
        assert response.status_code == 202
        identifier = response.json()['id']; deadline = time.monotonic()+120
        while time.monotonic() < deadline:
            data = client.get('/api/synthetic-reviews/'+identifier).json()
            if data['state'] in ('completed','failed'): break
            time.sleep(0.25)
        assert data['state'] == 'completed', data
        result = data['result']
        assert result['scenario']['employee_count'] == 240
        assert result['scenario']['dataset_seed'] and len(result['comparisons']) == 4
        assert result['queue'] and result['truth_cases'] and result['evidence_by_employee_id']
        assert all('labels' not in item for item in result['queue'])
        exported = client.get('/api/synthetic-reviews/'+identifier+'/export?format=csv')
        assert exported.status_code == 200 and b'SYNTHETIC EVALUATION ONLY' in exported.content
        pdf = client.get('/api/synthetic-reviews/'+identifier+'/export?format=pdf')
        assert pdf.status_code == 200 and pdf.content.startswith(b'%PDF')
        with factory() as session: assert session.query(Employee).count() == 0
    engine.dispose()


def test_dispatch_recovers_queued_and_stale_jobs_but_not_disabled_actors(review_api):
    client, factory = review_api
    first = client.post('/api/synthetic-reviews',json={'scenario_index':0}).json()['id']
    second = client.post('/api/synthetic-reviews',json={'scenario_index':1}).json()['id']
    third = client.post('/api/synthetic-reviews',json={'scenario_index':2}).json()['id']
    with factory() as session:
        session.get(SyntheticReviewJob,second).state='running'
        session.get(SyntheticReviewJob,second).updated_at=utc_now()-timedelta(minutes=11)
        session.get(SyntheticReviewJob,third).state='running'
        session.get(SyntheticReviewJob,third).updated_at=utc_now()
        session.commit()
    found = []
    assert reviews.dispatch_once(factory, lambda context, identifier: found.append((context.organization_id,identifier))) == 2
    assert {identifier for _, identifier in found} == {first,second}
    with factory() as session:
        session.get(SystemUser,1).is_active=False; session.commit()
    assert reviews.dispatch_once(factory, lambda context, identifier: found.append((context.organization_id,identifier))) == 0


def test_submit_returns_claimed_job_when_dispatcher_wins_race(review_api, monkeypatch):
    client, factory = review_api
    def dispatcher_wins(context, identifier):
        with factory() as session:
            item = session.get(SyntheticReviewJob,identifier)
            item.state = 'running'; item.lease_token = str(uuid4()); session.commit()
        raise HTTPException(409, 'This review is still running.')
    monkeypatch.setattr('app.routers.synthetic_reviews.start', dispatcher_wins)
    response = client.post('/api/synthetic-reviews',json={'scenario_index':0})
    assert response.status_code == 202 and response.json()['state'] == 'running'
