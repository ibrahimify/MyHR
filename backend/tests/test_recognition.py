"""Recognition workflows: atomic audit, cap, tenant boundaries and resolution."""
import json
from unittest.mock import patch
import pytest
from tests.test_employees import api, employee_payload
from src.database.models import AuditLog, Commendation, Sanction, ReferenceCounter


def recipient(client):
    response = client.post("/api/employees", json=employee_payload())
    assert response.status_code == 201
    return response.json()["id"]


def award(employee_id, **changes):
    return dict(title="Synthetic award", description="Synthetic evidence", category=2,
                employee_ids=[employee_id]) | changes


def sanction(employee_id, **changes):
    return dict(employee_id=employee_id, sanction_type="written_warning",
                reason="Synthetic reason", delay_months=3) | changes


def test_issue_cap_team_skip_and_audit(api):
    client, factory = api
    first = recipient(client)
    second = recipient(client)
    refs = []
    for _ in range(3):
        response = client.post("/api/commendations", json=award(first))
        assert response.status_code == 201, response.text
        assert response.json()["months_impact"] == -3
        refs.append(response.json()["reference"])
    assert len(set(refs)) == 3
    assert client.post("/api/commendations", json=award(first)).status_code == 409
    team = client.post("/api/commendations", json=award(first, employee_ids=[first, second]))
    assert team.status_code == 201
    assert team.json()["employee_ids"] == [second]
    assert len(team.json()["skipped"]) == 1
    with factory() as session:
        audits = session.query(AuditLog).filter_by(action="commendation.issue").all()
        assert len(audits) == 4
        for row in audits:
            assert row.organization_id == 1 and row.performed_by_id == 1
            assert row.performed_by_username == "local-admin" and row.performed_by_name
            assert row.before_value is None
            assert json.loads(row.after_value)["employee_ids"]
    options = client.get("/api/recognition/options").json()["items"]
    assert {e["id"]:e["commendation_count"] for e in options} == {first:3, second:1}


def test_sanction_resolution_is_audited_once(api):
    client, factory = api
    employee_id = recipient(client)
    response = client.post("/api/sanctions", json=sanction(employee_id))
    assert response.status_code == 201, response.text
    sid = response.json()["id"]
    resolved = client.post(f"/api/sanctions/{sid}/resolve")
    assert resolved.status_code == 200 and resolved.json()["is_resolved"]
    assert resolved.json()["resolved_at"]
    assert client.post(f"/api/sanctions/{sid}/resolve").status_code == 409
    assert client.post("/api/sanctions/99999/resolve").status_code == 404
    with factory() as session:
        audit = session.query(AuditLog).filter_by(action="sanction.resolve").one()
        assert not json.loads(audit.before_value)["is_resolved"]
        assert json.loads(audit.after_value)["is_resolved"]


def test_foreign_relationships_and_history_are_hidden(api):
    client, factory = api
    eid = recipient(client)
    assert client.post("/api/commendations", json=award(eid, employee_ids=[eid,20])).status_code == 422
    assert client.post("/api/sanctions", json=sanction(20)).status_code == 422
    with factory() as session:
        foreign = Sanction(organization_id=2, sanction_ref="FOREIGN", employee_id=20,
            sanction_type="suspension", reason="Foreign", delay_months=1, issued_by_id=2)
        foreign_award = Commendation(organization_id=2, commendation_ref="FOREIGN", title="Foreign",
            category=1, months_impact=-1, issued_by_id=2)
        session.add_all([foreign, foreign_award]); session.commit(); sid=foreign.id
    assert client.post(f"/api/sanctions/{sid}/resolve").status_code == 404
    for path in ("commendations", "sanctions"):
        assert client.get(f"/api/{path}").json()["items"] == []
    assert 20 not in [e["id"] for e in client.get("/api/recognition/options").json()["items"]]


@pytest.mark.parametrize("changes", [{"category":0}, {"employee_ids":[]}, {"employee_ids":[True]},
    {"organization_id":2}, {"title":" "}, {"category":True}])
def test_invalid_awards_leave_no_records(api, changes):
    client, factory = api
    eid = recipient(client)
    assert client.post("/api/commendations", json=award(eid, **changes)).status_code == 422
    with factory() as session:
        assert session.query(Commendation).count() == 0
        assert session.query(AuditLog).filter_by(action="commendation.issue").count() == 0


@pytest.mark.parametrize("changes", [{"delay_months":0}, {"delay_months":13},
    {"delay_months":True}, {"sanction_type":"unknown"}, {"reason":" "}])
def test_invalid_sanctions(api, changes):
    client, _ = api
    assert client.post("/api/sanctions", json=sanction(recipient(client), **changes)).status_code == 422


def test_audit_failure_rolls_back_record_reference_and_links(api):
    client, factory = api
    eid = recipient(client)
    with patch("src.services.recognition_service.log_action", side_effect=RuntimeError("audit unavailable")):
        with pytest.raises(RuntimeError, match="audit unavailable"):
            client.post("/api/commendations", json=award(eid))
    with factory() as session:
        assert session.query(Commendation).count() == 0
        assert session.query(ReferenceCounter).filter(ReferenceCounter.namespace.like("commendation:%")).count() == 0
