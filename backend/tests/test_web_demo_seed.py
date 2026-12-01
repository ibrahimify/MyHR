"""The demo seeder must never silently overwrite existing records."""
import importlib.util
from pathlib import Path

import httpx
import pytest

spec = importlib.util.spec_from_file_location("seed_web_demo", Path(__file__).resolve().parents[2] / "scripts" / "seed_web_demo.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
PEOPLE, seed = demo.PEOPLE, demo.seed


def client_for(handler):
    return httpx.Client(base_url="https://demo.example", transport=httpx.MockTransport(handler))


def test_complete_demo_is_idempotent_and_does_not_mutate():
    calls = []
    def handler(request):
        calls.append(request.method)
        if request.url.path.endswith("branding"):
            return httpx.Response(200, json={"name": "MyHR Demo Organization"})
        items = [{"employee_id": code, "first_name": first, "last_name": last} for code, first, last, _, _ in PEOPLE]
        return httpx.Response(200, json={"items": items, "total": len(items)})
    with client_for(handler) as client:
        assert seed(client, "MyHR Demo Organization") == "already present"
    assert calls == ["GET", "GET"]


@pytest.mark.parametrize("organization,items", [
    ("A different demo", []),
    ("MyHR Demo Organization", [{"employee_id": "DEMO-WEB-01", "first_name": "Someone", "last_name": "Else"}]),
    ("MyHR Demo Organization", [{"employee_id": "DEMO-WEB-01", "first_name": "Synthetic", "last_name": "Avery"}]),
])
def test_mismatched_tenant_or_existing_rows_are_never_modified(organization, items):
    calls = []
    def handler(request):
        calls.append(request.method)
        if request.url.path.endswith("branding"):
            return httpx.Response(200, json={"name": "MyHR Demo Organization"})
        return httpx.Response(200, json={"items": items, "total": len(items)})
    with client_for(handler) as client, pytest.raises(RuntimeError):
        seed(client, organization)
    assert all(method == "GET" for method in calls)


@pytest.mark.parametrize("expand_existing", [False, True])
def test_import_is_verified_and_uses_a_stable_idempotency_key(expand_existing):
    import json
    imported = False
    requests = []
    def handler(request):
        nonlocal imported
        requests.append((request.method, request.url.path))
        if request.url.path.endswith("branding"):
            data = {"name": "MyHR Demo Organization"}
        elif request.url.path == "/api/employees":
            rows = PEOPLE if imported else demo.INITIAL_PEOPLE if expand_existing else ()
            items = [{"employee_id": code, "first_name": first, "last_name": last} for code, first, last, _, _ in rows]
            data = {"items": items, "total": len(items)}
        elif request.url.path == "/api/titles" and request.method == "GET":
            data = {"items": []}
        elif request.url.path == "/api/titles":
            data = {**demo.TITLE, "id": 12}
        elif request.url.path.endswith("/preview"):
            count = len(PEOPLE) - (len(demo.INITIAL_PEOPLE) if expand_existing else 0)
            data = {"total": count, "valid": count}
        elif request.url.path == "/api/imports":
            payload = json.loads(request.content)
            assert payload["idempotency_key"] == (demo.KEY_EXPANSION if expand_existing else demo.KEY_ALL)
            assert ("DEMO-WEB-01" in payload["csv_text"]) is not expand_existing
            data = {"id": "job"}
        else:
            imported = True
            count = len(PEOPLE) - (len(demo.INITIAL_PEOPLE) if expand_existing else 0)
            data = {"id": "job", "state": "completed", "succeeded": count, "failed": 0}
        return httpx.Response(200, json=data)
    with client_for(handler) as client:
        assert seed(client, "MyHR Demo Organization") == "created"
    assert requests[-1] == ("GET", "/api/employees")
