"""Platform control plane authorization, consent and lifecycle semantics."""
from uuid import uuid4
import hashlib
import json
import pytest
from fastapi import HTTPException
from app.context import OrganizationContext, get_organization_context, verify_access_token
from app.db import get_identity_session
from app import platform_admin as platform
from app import imports
from src.database.models import Organization, PlatformAudit, PlatformInvitation, PlatformOrganizationStatus, SystemUser, Title, PromotionRule
from tests.test_employees import api


@pytest.fixture()
def control(api, monkeypatch):
    client, factory = api
    operator = str(uuid4()); recipient = str(uuid4()); other = str(uuid4())
    monkeypatch.setenv('MYHR_PLATFORM_ADMIN_SUBJECTS',operator)
    monkeypatch.setenv('MYHR_AUTH_MODE','supabase')
    identities = {operator:'operator@example.test',recipient:'admin@example.test',other:'other@example.test'}
    monkeypatch.setattr(platform,'verified_email',lambda session, subject: identities.get(subject))
    def identity_session():
        with factory() as session: yield session
    client.app.dependency_overrides[get_identity_session] = identity_session
    client.app.dependency_overrides[verify_access_token] = lambda: {'sub':operator}
    return client, factory, operator, recipient, other


def payload():
    return dict(name='New Organization',slug='new-organization',admin_name='First Admin',admin_email='admin@example.test')


def test_platform_access_is_server_owned_and_verified(control,monkeypatch):
    client, factory, operator, recipient, other = control
    assert client.get('/api/platform/me').status_code==200
    client.app.dependency_overrides[verify_access_token] = lambda: {'sub':other,'app_metadata':{'role':'superadmin'},'email':'operator@example.test'}
    assert client.get('/api/platform/organizations').status_code==403
    assert client.post('/api/platform/organizations',json=payload()).status_code==403
    client.app.dependency_overrides[verify_access_token] = lambda: None
    assert client.get('/api/platform/me').status_code==401
    monkeypatch.setenv('MYHR_PLATFORM_ADMIN_SUBJECTS','')
    client.app.dependency_overrides[verify_access_token] = lambda: {'sub':operator}
    assert client.get('/api/platform/me').status_code==403


def test_create_organization_provisions_defaults_and_consent(control):
    client, factory, operator, recipient, other = control
    response=client.post('/api/platform/organizations',json=payload())
    assert response.status_code==201 and response.headers['cache-control']=='no-store'
    data=response.json(); org_id=data['organization']['id']; invite=data['invitation']
    with factory() as session:
        row=session.get(PlatformInvitation,invite['id'])
        assert row.token_digest==hashlib.sha256(invite['token'].encode()).hexdigest()
        assert session.query(Title).filter_by(organization_id=org_id).count()==8
        assert session.query(PromotionRule).filter_by(organization_id=org_id).count()==6
        assert session.query(SystemUser).filter_by(organization_id=org_id).count()==0
        assert all(invite['token'] not in row.detail for row in session.query(PlatformAudit))
    assert client.post('/api/platform/organizations',json=payload()).status_code==409
    path='/api/platform/invitations/'+invite['id']+'/accept'
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':other,'email':'admin@example.test'}
    assert client.post(path,json={'token':invite['token']}).status_code==404
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':recipient}
    assert client.post(path,json={'token':'x'*43}).status_code==404
    assert client.post(path,json={'token':invite['token']}).status_code==200
    assert client.post(path,json={'token':invite['token']}).status_code==404
    with factory() as session:
        actor=session.query(SystemUser).filter_by(auth_user_id=recipient).one()
        assert actor.organization_id==org_id and actor.role=='admin' and actor.username=='admin@example.test'
        assert session.query(PlatformAudit).filter_by(organization_id=org_id,action='platform.admin_accept').count()==1
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':operator}
    assert client.post(f'/api/platform/organizations/{org_id}/invitations',json={'admin_email':'other@example.test','admin_name':'Other'}).status_code==409


def test_replacement_revokes_previous_and_suspension_blocks_access(control):
    client, factory, operator, recipient, other = control
    created=client.post('/api/platform/organizations',json=payload()).json(); org=created['organization']; first=created['invitation']
    response=client.post(f"/api/platform/organizations/{org['id']}/invitations",json={'admin_email':'admin@example.test','admin_name':'First Admin'})
    assert response.status_code==201; second=response.json()
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':recipient}
    path='/api/platform/invitations/'
    assert client.post(path+first['id']+'/accept',json={'token':first['token']}).status_code==404
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':operator}
    suspended=client.patch(f"/api/platform/organizations/{org['id']}/status",json={'is_active':False,'revision':org['revision']})
    assert suspended.status_code==200 and suspended.json()['is_active'] is False
    assert client.patch(f"/api/platform/organizations/{org['id']}/status",json={'is_active':True,'revision':org['revision']}).status_code==409
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':recipient}
    assert client.post(path+second['id']+'/accept',json={'token':second['token']}).status_code==404
    with factory() as session:
        with pytest.raises(HTTPException) as exc: imports.actor_for(session,OrganizationContext(org['id'],None,'admin'))
        assert exc.value.status_code==403
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':operator}
    resumed=client.patch(f"/api/platform/organizations/{org['id']}/status",json={'is_active':True,'revision':suspended.json()['revision']})
    assert resumed.status_code==200 and resumed.json()['is_active'] is True
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':recipient}
    assert client.post(path+second['id']+'/accept',json={'token':second['token']}).status_code==200
    with factory() as session:
        actor=session.query(SystemUser).filter_by(auth_user_id=recipient).one()
        result=get_organization_context({'sub':recipient},session)
        assert result.organization_id==org['id'] and result.user_id==actor.id

def test_suspended_tenant_denies_identity_and_interrupts_import(control):
    from app import synthetic_reviews
    from src.database.models import ImportJob
    client, factory, operator, recipient, other = control
    created=client.post('/api/platform/organizations',json=payload()).json(); org=created['organization']; invite=created['invitation']
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':recipient}
    assert client.post('/api/platform/invitations/'+invite['id']+'/accept',json={'token':invite['token']}).status_code==200
    with factory() as session:
        profile=session.query(SystemUser).filter_by(auth_user_id=recipient).one(); actor_id=profile.id
        job=ImportJob(id=str(uuid4()),organization_id=org['id'],actor_id=actor_id,idempotency_key=str(uuid4()),request_digest='a'*64,
                      total=1,processed=0,succeeded=0,failed=0,rows_json='[]',results_json='[]',state='queued')
        session.add(job); session.commit(); job_id=job.id
    client.app.dependency_overrides[verify_access_token]=lambda:{'sub':operator}
    assert client.patch(f"/api/platform/organizations/{org['id']}/status",json={'is_active':False,'revision':org['revision']}).status_code==200
    with factory() as session:
        with pytest.raises(HTTPException) as denied: get_organization_context({'sub':recipient},session)
        assert denied.value.status_code==403
        assert not imports.process_one(session,OrganizationContext(org['id'],actor_id,'admin',recipient),job_id)
        assert session.get(ImportJob,job_id).state=='interrupted'
    with factory() as session:
        fake = type('Job',(),{'actor_id':actor_id})()
        assert not synthetic_reviews._actor_valid(session,OrganizationContext(org['id'],actor_id,'admin',recipient),fake)
