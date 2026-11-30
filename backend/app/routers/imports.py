"""Administrator-only durable employee imports and polling."""
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.context import get_authorized_session
from app.routers.audit import admin
from app.imports import create_job, get_job, job_data, parse_csv, resume_job, schedule, validate_row, local_lock
from app.schemas.employees import EmployeeCreate
from src.database.models import Employee, ImportJob
from src.services.employee_service import (_tenant_record, _optional_tenant_record, _optional_manager,
                                           _validate_salary, _validate_dates, EmployeeServiceError)
from src.database.models import Title, OrgUnit

router = APIRouter(prefix="/api/imports", tags=["employee import jobs"])


class CsvInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    csv_text: str = Field(min_length=1, max_length=1_000_000)


class ImportInput(CsvInput):
    idempotency_key: UUID


@router.get("/template")
def template(context=Depends(admin)):
    headers = [name for name in EmployeeCreate.model_fields]
    return Response(",".join(headers) + "\r\n", media_type="text/csv",
                    headers={"Cache-Control": "no-store", "Content-Disposition": 'attachment; filename="myhr-import-template.csv"'})


@router.post("/preview")
def preview(body: CsvInput, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    rows = parse_csv(body.csv_text)
    results = []; seen = set()
    for index, raw in enumerate(rows):
        values, errors = validate_row(raw)
        if not errors:
            try:
                title = _tenant_record(session, Title, context.organization_id, values["title_id"], "Title")
                _optional_tenant_record(session, OrgUnit, context.organization_id, values["org_unit_id"], "Organization unit")
                _optional_manager(session, context.organization_id, values["reports_to_id"])
                _validate_salary(title, values["base_salary"])
                model = EmployeeCreate.model_validate(values)
                _validate_dates(model.date_of_birth, model.join_date)
                email = values.get("work_email")
                if email:
                    if email in seen or session.query(Employee.id).filter(Employee.organization_id == context.organization_id, func.lower(Employee.work_email) == email).first():
                        errors.append("Work email already exists or is duplicated in this file.")
                    seen.add(email)
            except EmployeeServiceError as exc:
                errors.append(str(exc))
        results.append(dict(row=index+1, name=" ".join(raw.get(key, "") for key in ("first_name", "last_name")),
                            status="invalid" if errors else "valid", errors=errors))
    response.headers["Cache-Control"] = "no-store"
    return dict(total=len(rows), valid=sum(item["status"] == "valid" for item in results), results=results)


@router.post("", status_code=202)
def submit(body: ImportInput, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    rows = parse_csv(body.csv_text)
    with local_lock:
        job = create_job(session, context, rows, str(body.idempotency_key))
    data = job_data(job)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Location"] = f"/api/imports/{job.id}"
    schedule(context, job.id)
    return data


@router.get("")
def jobs(response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    return dict(items=[job_data(job, False) for job in session.query(ImportJob).filter_by(organization_id=context.organization_id)
                      .order_by(ImportJob.created_at.desc(), ImportJob.id).limit(20)])


@router.get("/{job_id}")
def status(job_id: UUID, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    return job_data(get_job(session, context.organization_id, str(job_id)))


@router.post("/{job_id}/resume", status_code=202)
def resume(job_id: UUID, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    with local_lock:
        job = resume_job(session, context, str(job_id))
    data = job_data(job)
    response.headers["Cache-Control"] = "no-store"
    schedule(context, job.id)
    return data
