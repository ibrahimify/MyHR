"""Desktop-compatible onboarding columns and pure conversion helpers.

Kept free of Qt so the desktop and web use the same format vocabulary.
"""
from datetime import datetime, timedelta
import re
from src.core.time import utc_now

REQUIRED_COLUMNS = [
    "first_name", "last_name", "department", "degree",
    "position", "join_date", "base_salary"
]

OPTIONAL_COLUMNS = [
    "division", "unit", "team", "work_email", "work_phone",
    "personal_email", "phone", "address", "status",
    "manager_employee_id", "manager_work_email", "commendation_months",
    "active_sanction_months", "sanction_type", "latest_performance_score",
    "performance_review_type", "performance_review_period",
    "goal_score", "competency_score", "conduct_score", "teamwork_score"
]

TEMPLATE_HEADERS = ["employee_id"] + REQUIRED_COLUMNS + OPTIONAL_COLUMNS

STATUSES = {"active", "inactive", "on_leave", "terminated"}
SANCTION_TYPES = {
    "verbal_warning": "verbal_warning",
    "verbal warning": "verbal_warning",
    "written_warning": "written_warning",
    "written warning": "written_warning",
    "suspension": "suspension",
    "final_warning": "final_warning",
    "final warning": "final_warning",
}

COLUMN_ALIASES = {
    "first": "first_name",
    "firstname": "first_name",
    "first_name": "first_name",
    "first_name_": "first_name",
    "first_name_required": "first_name",
    "employee_id": "employee_id",
    "employee_number": "employee_id",
    "staff_id": "employee_id",
    "worker_id": "employee_id",
    "last": "last_name",
    "lastname": "last_name",
    "last_name": "last_name",
    "surname": "last_name",
    "email": "work_email",
    "work_email": "work_email",
    "work_email_address": "work_email",
    "company_email": "work_email",
    "department": "department",
    "dept": "department",
    "division": "division",
    "unit": "unit",
    "team": "team",
    "degree": "degree",
    "education": "degree",
    "position": "position",
    "job_title": "position",
    "title": "position",
    "join_date": "join_date",
    "joining_date": "join_date",
    "hire_date": "join_date",
    "start_date": "join_date",
    "salary": "base_salary",
    "base_salary": "base_salary",
    "monthly_salary": "base_salary",
    "work_phone": "work_phone",
    "phone": "phone",
    "mobile": "phone",
    "personal_email": "personal_email",
    "address": "address",
    "status": "status",
    "manager_email": "manager_work_email",
    "manager_id": "manager_employee_id",
    "manager_employee_id": "manager_employee_id",
    "reports_to_id": "manager_employee_id",
    "manager_work_email": "manager_work_email",
    "reports_to_email": "manager_work_email",
    "commendation_months": "commendation_months",
    "commendation_credit_months": "commendation_months",
    "active_sanction_months": "active_sanction_months",
    "sanction_months": "active_sanction_months",
    "sanction_type": "sanction_type",
    "latest_performance_score": "latest_performance_score",
    "performance_score": "latest_performance_score",
    "review_score": "latest_performance_score",
    "performance_review_type": "performance_review_type",
    "review_type": "performance_review_type",
    "performance_review_period": "performance_review_period",
    "review_period": "performance_review_period",
    "goal_score": "goal_score",
    "competency_score": "competency_score",
    "role_competency_score": "competency_score",
    "conduct_score": "conduct_score",
    "teamwork_score": "teamwork_score",
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def _normalize_header(header):
    text = str(header or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return COLUMN_ALIASES.get(text, text)


def _canonical_row(raw):
    output = {}
    for key, value in (raw or {}).items():
        canonical = _normalize_header(key)
        if not canonical:
            continue
        text = _cell_to_text(value)
        if canonical not in output or text:
            output[canonical] = text
    return output


def _cell_to_text(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    return str(value).strip()


def _excel_col_index(ref):
    letters = "".join(ch for ch in ref if ch.isalpha()).upper()
    index = 0
    for char in letters:
        index = index * 26 + (ord(char) - ord("A") + 1)
    return max(index, 1)


def _xlsx_cell_value(cell, shared_strings, namespace):
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(
            text_node.text or "" for text_node in cell.findall(".//a:t", namespace)
        )

    value_node = cell.find("a:v", namespace)
    value = value_node.text if value_node is not None else ""
    if cell_type == "s" and value:
        try:
            return shared_strings[int(value)]
        except (ValueError, IndexError):
            return value
    return value or ""


def _value(value):
    return str(value or "").strip()


def _title_column(column):
    return column.replace("_", " ").title()


def _normalize_degree(value):
    text = _value(value).lower()
    mapping = {"bsc": "BSc", "msc": "MSc", "phd": "PhD", "other": "Other"}
    return mapping.get(text)


def _parse_date(value):
    text = _value(value)
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return None


def _parse_float(value):
    text = _value(value).replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _parse_int(value, default=0):
    text = _value(value)
    if not text:
        return default
    try:
        return int(float(text))
    except ValueError:
        return -999


def _event_date_for(join_date):
    now = utc_now()
    candidate = now - timedelta(days=45)
    if join_date and candidate < join_date:
        return min(now, join_date + timedelta(days=30))
    return candidate


