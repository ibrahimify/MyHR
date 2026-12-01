"""Authorization and stale-write checks without reliance on RLS."""
from app.context import OrganizationContext, get_organization_context
from src.database.models import AuditLog, OrganizationInvitation, OrganizationSettings, SystemUser
from tests.test_employees import api


def test_settings_are_scoped_validated_and_audited(api):
    client, factory = api
    initial = client.get('/api/settings').json()
    assert initial['revision'] == 0
    values = initial | dict(name='Updated tenant', fiscal_start='02-29', timezone='Europe/Budapest')
    result = client.put('/api/settings', json=values)
    assert result.status_code == 200 and result.json()['revision'] == 1
    assert client.get('/api/settings/branding').json()['name'] == 'Updated tenant'
    assert client.put('/api/settings', json=values).status_code == 409
    assert client.put('/api/settings', json=result.json() | {'timezone':'Not/AZone'}).status_code == 422
    with factory() as s:
        assert s.get(OrganizationSettings, 2) is None
        assert s.query(AuditLog).filter_by(organization_id=1,action='settings.general').count() == 1
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(2, 2, 'admin')
    assert client.get('/api/settings').json()['name'] != 'Updated tenant'
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1, 1, 'hr_officer')
    assert client.get('/api/settings/branding').json()['name'] == 'Updated tenant'
    assert client.get('/api/settings').status_code == 403
    assert client.get('/api/settings/users').status_code == 403


def test_users_protect_last_admin_and_cross_tenant_records(api):
    client, factory = api
    user = client.get('/api/settings/users').json()['items'][0]
    payload = dict(full_name=user['full_name'],role=user['role'],is_active=False,revision=user['revision'])
    assert client.put('/api/settings/users/1',json=payload).status_code == 409
    assert client.put('/api/settings/users/2',json=payload).status_code == 404
    with factory() as s:
        s.add(SystemUser(id=3,organization_id=1,username='hr',password_hash='unused',role='hr_officer',full_name='HR',is_active=True))
        s.commit()
    hr = next(item for item in client.get('/api/settings/users').json()['items'] if item['id']==3)
    changed = client.put('/api/settings/users/3',json=dict(full_name='Updated HR',role='hr_officer',is_active=False,revision=hr['revision']))
    assert changed.status_code == 200 and not changed.json()['is_active']
    assert client.put('/api/settings/users/3',json=dict(full_name='Other',role='admin',is_active=True,revision=hr['revision'])).status_code == 409
    with factory() as s:
        entry = s.query(AuditLog).filter_by(organization_id=1,action='settings.user_deactivate').one()
        assert 'password' not in entry.after_value and 'unused' not in entry.after_value


def test_invitation_secret_is_not_stored_or_audited(api):
    import hashlib
    client, factory = api
    response = client.post('/api/settings/invitations',json={'email':'invitee@example.test','full_name':'Invitee','role':'hr_officer'})
    assert response.status_code == 201 and response.headers['cache-control'] == 'no-store'
    invite = response.json()
    with factory() as s:
        row = s.get(OrganizationInvitation, invite['id'])
        assert row.token_digest == hashlib.sha256(invite['token'].encode()).hexdigest()
        assert invite['token'] not in s.query(AuditLog).filter_by(action='settings.user_invite').one().after_value
    assert client.post('/api/settings/invitations/'+invite['id']+'/accept',json={'token':invite['token']}).status_code == 401
    client.app.dependency_overrides[get_organization_context] = lambda: OrganizationContext(1,1,'hr_officer')
    assert client.post('/api/settings/invitations',json={'email':'x@example.test','full_name':'X','role':'admin'}).status_code == 403


def test_invitation_requires_matching_verified_identity_and_is_single_use(api, monkeypatch):
    from uuid import uuid4
    from app.context import verify_access_token
    from app.db import get_identity_session
    from app import tenant_admin
    client, factory = api
    def identity_session():
        with factory() as session: yield session
    client.app.dependency_overrides[get_identity_session] = identity_session
    subject = str(uuid4())
    client.app.dependency_overrides[verify_access_token] = lambda: {'sub':subject, 'email':'forged@example.test'}
    invite = client.post('/api/settings/invitations',json={'email':'invitee@example.test','full_name':'Invitee','role':'hr_officer'}).json()
    url = '/api/settings/invitations/'+invite['id']+'/accept'
    monkeypatch.setattr(tenant_admin, 'verified_email', lambda session, sub:'wrong@example.test')
    assert client.post(url,json={'token':invite['token']}).status_code == 404
    monkeypatch.setattr(tenant_admin, 'verified_email', lambda session, sub:'invitee@example.test')
    assert client.post(url,json={'token':'x'*43}).status_code == 404
    assert client.post(url,json={'token':invite['token']}).status_code == 200
    assert client.post(url,json={'token':invite['token']}).status_code == 404
    with factory() as s:
        row = s.query(SystemUser).filter_by(auth_user_id=subject).one()
        assert row.organization_id == 1 and row.role == 'hr_officer' and row.username == 'invitee@example.test'
        assert s.query(AuditLog).filter_by(action='settings.user_create',organization_id=1,target_id=row.id).count() == 1


def test_expired_revoked_and_issuer_disabled_invitations_cannot_be_accepted(api, monkeypatch):
    from datetime import timedelta
    from uuid import uuid4
    from app.context import verify_access_token
    from app.db import get_identity_session
    from app import tenant_admin
    from src.core.time import utc_now
    client, factory = api
    def identity_session():
        with factory() as session: yield session
    client.app.dependency_overrides[get_identity_session] = identity_session
    client.app.dependency_overrides[verify_access_token] = lambda: {'sub':str(uuid4())}
    monkeypatch.setattr(tenant_admin, 'verified_email', lambda session, sub:'invitee@example.test')
    for mode in ('expired','revoked','issuer'):
        with factory() as s:
            s.get(SystemUser,1).is_active=True; s.commit()
        result=client.post('/api/settings/invitations',json={'email':'invitee@example.test','full_name':'Invitee','role':'hr_officer'}).json()
        with factory() as s:
            item=s.get(OrganizationInvitation,result['id'])
            if mode=='expired': item.expires_at=utc_now()-timedelta(seconds=1)
            if mode=='revoked': item.revoked_at=utc_now()
            if mode=='issuer': s.get(SystemUser,1).is_active=False
            s.commit()
        response=client.post('/api/settings/invitations/'+result['id']+'/accept',json={'token':result['token']})
        assert response.status_code == (409 if mode=='issuer' else 404)
    with factory() as s:
        assert s.query(SystemUser).filter_by(username='invitee@example.test').count()==0
