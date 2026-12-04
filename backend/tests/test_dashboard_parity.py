"""Desktop dashboard snapshots, YTD boundaries and tenant-safe priority signals."""
from datetime import datetime

from app.context import OrganizationContext, get_organization_context
from src.database.models import Employee, Title, Commendation, Sanction
from tests.test_employees import api


def add_employee(session, reference, *, created=None, joined=None, title_id=1, status="active"):
    employee = Employee(organization_id=1, employee_id=reference, first_name=reference,
        last_name="Synthetic", degree="BSc", position="Analyst", title_id=title_id,
        join_date=joined or datetime(2020, 1, 1), created_at=created or datetime(2026, 1, 1),
        base_salary=2500, status=status)
    session.add(employee)
    session.flush()
    return employee


def test_ytd_comparisons_use_desktop_cutoffs_and_hide_foreign_counts(api, monkeypatch):
    client, factory = api
    now = datetime(2026, 6, 15, 12)
    monkeypatch.setattr("src.services.web_reporting_service.utc_now", lambda: now)
    monkeypatch.setattr("src.database.connection.utc_now", lambda: now)
    with factory() as session:
        own = add_employee(session, "OWN-1", created=datetime(2026, 1, 1))
        add_employee(session, "OWN-2", created=now)
        add_employee(session, "PREVIOUS", created=datetime(2025, 6, 14, 23, 59))
        add_employee(session, "PREVIOUS-CUTOFF", created=datetime(2025, 6, 15))
        add_employee(session, "FUTURE", created=datetime(2026, 6, 15, 13))
        for org, actor, date, ref in [(1, 1, datetime(2026, 1, 1), "CURRENT"),
                (1, 1, now, "CURRENT-END"), (1, 1, datetime(2025, 2, 1), "PREVIOUS"),
                (1, 1, datetime(2025, 6, 15), "CUTOFF"),
                (1, 1, datetime(2026, 6, 15, 13), "FUTURE"), (2, 2, now, "FOREIGN")]:
            session.add(Commendation(organization_id=org, commendation_ref=ref, title="Synthetic",
                category=1, months_impact=-1, issued_by_id=actor, issued_at=date))
            session.add(Sanction(organization_id=org, sanction_ref=ref,
                employee_id=own.id if org == 1 else 20, sanction_type="written_warning",
                reason="Synthetic", delay_months=2, issued_by_id=actor, issued_at=date,
                is_resolved=ref == "CURRENT-END"))
        session.commit()
    for role in ["admin", "hr_officer"]:
        client.app.dependency_overrides[get_organization_context] = lambda role=role: OrganizationContext(1, 1, role)
        response = client.get("/api/dashboard")
        assert response.status_code == 200 and response.headers["cache-control"] == "private, no-store"
        data = response.json()
        assert data["total_employees"] == 5
        assert data["comparative_ytd"] == {
            key: {"current": 2, "previous": 1, "delta": "+100%"}
            for key in ["employees", "commendations", "sanctions"]}
        assert data["commendations_this_year"] == 2
        assert data["attention_signals"]["active_sanctions"] == 4
        assert data["attention_signals"]["sanction_delay_months"] == 8


def test_priority_buckets_are_disjoint_and_exclude_inactive_or_new_staff(api, monkeypatch):
    client, factory = api
    now = datetime(2026, 1, 15, 12)
    monkeypatch.setattr("src.services.web_reporting_service.utc_now", lambda: now)
    with factory() as session:
        other = Title(organization_id=1, name="Other", label="Other", base_salary_min=0, base_salary_max=0)
        session.add(other)
        session.flush()
        rows = [add_employee(session, name, joined=date, title_id=title, status=status) for name, date, title, status in [
            ("DUE", datetime(2020, 1, 1), 1, "active"),
            ("NEXT-30", datetime(2020, 2, 10), 1, "active"),
            ("NEXT-60", datetime(2020, 3, 5), 1, "active"),
            ("NEXT-90", datetime(2020, 4, 5), other.id, "active"),
            ("INACTIVE", datetime(2020, 2, 10), 1, "inactive"),
            ("NEW", datetime(2025, 2, 10), 1, "active"),
        ]]
        ids = [row.id for row in rows]
        session.commit()
    races = {ids[0]: {"has_next_level": True, "eligible": True, "months_remaining": 0},
        ids[1]: {"has_next_level": True, "eligible": False, "months_remaining": 3},
        ids[2]: {"has_next_level": True, "eligible": False, "months_remaining": 4},
        ids[3]: {"has_next_level": False, "eligible": True, "months_remaining": 0},
        ids[4]: {"has_next_level": True, "eligible": True, "months_remaining": 0},
        ids[5]: {"has_next_level": True, "eligible": False, "months_remaining": 12}}
    monkeypatch.setattr("src.services.web_reporting_service.calculate_months_remaining_batch", lambda employees, session: races)
    monkeypatch.setattr("src.services.web_reporting_service.get_increment_due_employees",
        lambda session: session.query(Employee).filter_by(id=ids[0], organization_id=1).all())
    data = client.get("/api/dashboard").json()
    assert data["promotion_pipeline"] == {"eligible_now": 1, "due_three": 1, "due_six": 1}
    assert data["eligible_promotions"] == 1
    assert data["increment_queue"] == {"due_now": 1, "next_30": 1, "next_60": 1, "next_90": 1}
    assert data["attention_signals"]["other_track"] == 1
    assert data["comparative_ytd"]["commendations"]["delta"] == "0%"


def test_leap_day_previous_ytd_and_zero_baseline_are_defined(api, monkeypatch):
    client, factory = api
    now = datetime(2024, 2, 29, 12)
    monkeypatch.setattr("src.services.web_reporting_service.utc_now", lambda: now)
    with factory() as session:
        add_employee(session, "LEAP", created=now)
        session.commit()
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    assert response.json()["comparative_ytd"]["employees"] == {"current": 1, "previous": 0, "delta": "+1"}


def test_upcoming_matches_desktop_stable_order_target_and_progress(api, monkeypatch):
    client, factory = api
    with factory() as session:
        target = Title(organization_id=1, name="L3", label="Target level", degree_requirement="BSc", base_salary_min=3000, base_salary_max=5000)
        session.add(target)
        session.flush()
        rows = [add_employee(session, name) for name in ["Z-FIRST", "A-SECOND", "M-THIRD", "B-FOURTH"]]
        ids, target_id = [row.id for row in rows], target.id
        session.commit()
    races = {employee_id: {"has_next_level": True, "eligible": i < 2, "months_remaining": 0 if i < 2 else i,
        "next_title_id": target_id, "progress_pct": 100 if i < 2 else 75} for i, employee_id in enumerate(ids)}
    monkeypatch.setattr("src.services.web_reporting_service.calculate_months_remaining_batch", lambda employees, session: races)
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    upcoming = response.json()["upcoming"]
    assert [row["name"] for row in upcoming] == ["Z-FIRST Synthetic", "A-SECOND Synthetic", "M-THIRD Synthetic"]
    assert [row["next_title"] for row in upcoming] == ["L3"] * 3
    assert [row["progress_pct"] for row in upcoming] == [100, 100, 75]
