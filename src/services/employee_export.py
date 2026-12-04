"""Administrator-only work directory CSV; no credentials or private contacts."""
import csv
from io import StringIO
from src.database.models import Employee, OrgUnit, Title
from src.services.tenant_scope import tenant_scope

HEADERS = {
    "en": ["Employee reference", "Name", "Degree", "Position", "Title", "Organization unit", "Base salary", "Status", "Join date", "Work email", "Work phone"],
    "hu": ["Munkatársi azonosító", "Név", "Végzettség", "Munkakör", "Besorolás", "Szervezeti egység", "Alapbér", "Állapot", "Belépés dátuma", "Munkahelyi e-mail", "Munkahelyi telefon"],
    "ar": ["مرجع الموظف", "الاسم", "المؤهل", "المنصب", "الدرجة", "الوحدة التنظيمية", "الراتب الأساسي", "الحالة", "تاريخ الانضمام", "البريد الوظيفي", "هاتف العمل"],
}

def directory_csv(session, organization_id, language="en"):
    def safe(value):
        value = "" if value is None else str(value)
        return "'" + value if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")) else value
    output = StringIO(newline="")
    writer = csv.writer(output); writer.writerow(HEADERS[language]); count = 0
    with tenant_scope(session, organization_id):
        titles = dict(session.query(Title.id, Title.name).filter_by(organization_id=organization_id).all())
        units = dict(session.query(OrgUnit.id, OrgUnit.name).filter_by(organization_id=organization_id).all())
        for employee in session.query(Employee).filter_by(organization_id=organization_id).order_by(Employee.id).yield_per(500):
            count += 1
            writer.writerow([safe(value) for value in (employee.employee_id, employee.full_name, employee.degree,
                employee.position, titles.get(employee.title_id, ""), units.get(employee.org_unit_id, ""),
                employee.base_salary, employee.status, employee.join_date.date().isoformat() if employee.join_date else "",
                employee.work_email, employee.work_phone)])
    return ("\ufeff" + output.getvalue()).encode("utf-8"), count
