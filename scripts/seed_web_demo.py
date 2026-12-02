"""Create a small synthetic web demo through the authenticated API.

Supply MYHR_DEMO_API_URL, MYHR_DEMO_TOKEN and MYHR_DEMO_ORGANIZATION in the
environment. Never put the token in a command line or repository file.
"""
import csv
import io
import os
import time
from urllib.parse import urlsplit

import httpx


TITLE = {
    "name": "SYNTHETIC-DEMO",
    "label": "Synthetic demonstration role",
    "degree_requirement": "any",
    "base_salary_min": 1000,
    "base_salary_max": 10000,
    "currency": "EUR",
    "annual_increment_type": "percentage",
    "annual_increment_value": 0,
    "promotion_salary_increase_pct": 0,
}
INITIAL_PEOPLE = (
    ("DEMO-WEB-01", "Synthetic", "Avery", "2020-01-15", 3200),
    ("DEMO-WEB-02", "Synthetic", "Blake", "2021-05-10", 3700),
    ("DEMO-WEB-03", "Synthetic", "Casey", "2022-09-01", 4200),
)
PEOPLE = INITIAL_PEOPLE + tuple(
    (f"DEMO-WEB-{number:02d}", "Synthetic", f"Person {number:02d}",
     f"{2016 + number % 8}-01-15", 3000 + (number % 10) * 200)
    for number in range(4, 61)
)
KEY_ALL = "7eea5f71-8b3c-4c9d-87d7-ecb2dcfa8680"
KEY_EXPANSION = "e49e9aa1-1b0c-46ea-a53b-874779d65d13"


def checked(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    if not response.is_success:
        raise RuntimeError(f"{method} {path.split('?')[0]} returned HTTP {response.status_code}")
    return response.json()


def seed(client, expected_organization):
    branding = checked(client, "GET", "/api/settings/branding")
    if branding.get("name") != expected_organization or "demo" not in expected_organization.casefold():
        raise RuntimeError("The signed-in organization does not match the specified demo organization.")

    existing = checked(client, "GET", "/api/employees?search=DEMO-WEB-&page_size=100")
    expected = {row[0]: (row[1], row[2]) for row in PEOPLE}
    found = {row["employee_id"]: (row["first_name"], row["last_name"]) for row in existing["items"]}
    if existing["total"] != len(found) or any(found.get(key) != value for key, value in expected.items() if key in found):
        raise RuntimeError("Conflicting demo identifiers exist; no records were changed.")
    if found == expected:
        return "already present"
    initial = {row[0]: (row[1], row[2]) for row in INITIAL_PEOPLE}
    if found and found != initial:
        raise RuntimeError("Demo records are incomplete or contain unexpected identifiers; inspect before retrying.")
    people_to_import = PEOPLE[len(INITIAL_PEOPLE):] if found else PEOPLE
    key = KEY_EXPANSION if found else KEY_ALL

    titles = checked(client, "GET", "/api/titles")["items"]
    matches = [item for item in titles if item["name"].casefold() == TITLE["name"].casefold() or item["label"].casefold() == TITLE["label"].casefold()]
    if matches:
        if len(matches) != 1 or any(matches[0].get(key) != value for key, value in TITLE.items()):
            raise RuntimeError("A conflicting demonstration title exists; no employees were created.")
        title = matches[0]
    else:
        title = checked(client, "POST", "/api/titles", json=TITLE)

    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["employee_id", "first_name", "last_name", "degree", "position", "join_date", "base_salary", "title_id", "work_email"])
    for code, first, last, joined, salary in people_to_import:
        writer.writerow([code, first, last, "BSc", "Synthetic demonstration", joined, salary, title["id"], code.lower() + "@example.invalid"])
    payload = {"csv_text": output.getvalue()}
    preview = checked(client, "POST", "/api/imports/preview", json=payload)
    if preview["total"] != len(people_to_import) or preview["valid"] != len(people_to_import):
        raise RuntimeError("The demonstration import did not pass validation; no import was submitted.")
    job = checked(client, "POST", "/api/imports", json={**payload, "idempotency_key": key})
    for _ in range(120):
        job = checked(client, "GET", "/api/imports/" + job["id"])
        if job["state"] in ("completed", "completed_with_errors", "failed", "cancelled", "interrupted"):
            break
        time.sleep(2)
    if job["state"] != "completed" or job["succeeded"] != len(people_to_import) or job["failed"]:
        raise RuntimeError(f"Import did not complete successfully (state: {job['state']}); inspect the job before retrying.")
    result = checked(client, "GET", "/api/employees?search=DEMO-WEB-&page_size=100")
    actual = {row["employee_id"]: (row["first_name"], row["last_name"]) for row in result["items"]}
    if result["total"] != len(PEOPLE) or actual != expected:
        raise RuntimeError("The completed demo import could not be verified in the employee directory.")
    return "created"


def main():
    url = os.environ["MYHR_DEMO_API_URL"].rstrip("/")
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment or parts.path:
        raise RuntimeError("The demo API URL must use HTTPS.")
    token = os.environ["MYHR_DEMO_TOKEN"]
    organization = os.environ["MYHR_DEMO_ORGANIZATION"]
    with httpx.Client(base_url=url, headers={"Authorization": "Bearer " + token}, timeout=60) as client:
        print("Synthetic demo:", seed(client, organization))


if __name__ == "__main__":
    main()
