"""Administrator-only durable employee imports and polling."""
from uuid import UUID
import base64
import binascii
from typing import Literal
from io import StringIO
import csv

from fastapi import APIRouter, Depends, Response, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.context import get_authorized_session
from app.config import get_settings
from app.routers.audit import admin
from app.imports import create_job, get_job, job_data, parse_csv, resume_job, schedule, validate_row, local_lock, plan_rows, preview_rows, cancel_job, purge_job
from app.schemas.employees import EmployeeCreate
from app.import_files import parse_xlsx, xlsx_template
from src.services.import_format import TEMPLATE_HEADERS
from src.database.models import Employee, ImportJob
from src.services.employee_service import (_tenant_record, _optional_tenant_record, _optional_manager,
                                           _validate_salary, _validate_dates, EmployeeServiceError)
from src.database.models import Title, OrgUnit

router = APIRouter(prefix="/api/imports", tags=["employee import jobs"])


@router.get("/policy")
def policy(response: Response, context=Depends(admin)):
    settings = get_settings()
    response.headers["Cache-Control"] = "no-store"
    return dict(upload_retention_days=settings.import_upload_retention_days,
                result_retention_days=settings.import_result_retention_days,
                automatic_recovery=settings.import_dispatcher_enabled)


class CsvInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    csv_text: str | None = Field(default=None, min_length=1, max_length=1_000_000)
    xlsx_base64: str | None = Field(default=None, min_length=1, max_length=1_333_336)

    @model_validator(mode="after")
    def one_file(self):
        if (self.csv_text is None) == (self.xlsx_base64 is None):
            raise ValueError("Supply exactly one CSV or XLSX file.")
        return self

    def rows(self):
        if self.csv_text is not None: return parse_csv(self.csv_text)
        try: return parse_xlsx(base64.b64decode(self.xlsx_base64, validate=True))
        except (binascii.Error, ValueError) as exc: raise HTTPException(422, "Invalid XLSX encoding.") from exc


class ImportInput(CsvInput):
    idempotency_key: UUID


@router.get("/template")
def template(format: Literal["csv", "xlsx"] = "csv", kind: Literal["onboarding", "employee"] = "onboarding", context=Depends(admin)):
    headers = TEMPLATE_HEADERS if kind == "onboarding" else list(EmployeeCreate.model_fields)
    content = ",".join(headers) + "\r\n" if format == "csv" else xlsx_template(headers)
    return Response(content, media_type="text/csv" if format == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Cache-Control": "no-store", "Content-Disposition": f'attachment; filename="myhr-import-template.{format}"'})


@router.post("/preview")
def preview(body: CsvInput, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    rows = body.rows()
    results = preview_rows(session, context.organization_id, plan_rows(rows))
    response.headers["Cache-Control"] = "no-store"
    return dict(total=len(rows), valid=sum(item["status"] == "valid" for item in results), results=results)


@router.post("", status_code=202)
def submit(body: ImportInput, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    rows = body.rows()
    with local_lock:
        job = create_job(session, context, rows, str(body.idempotency_key))
    data = job_data(job)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Location"] = f"/api/imports/{job.id}"
    schedule(context, job.id)
    return data


@router.get("")
def jobs(response: Response, page: int = Query(default=1, ge=1), page_size: int = Query(default=20,ge=1,le=100), context=Depends(admin), session: Session = Depends(get_authorized_session)):
    response.headers["Cache-Control"] = "no-store"
    query = session.query(ImportJob).filter_by(organization_id=context.organization_id)
    return dict(items=[job_data(job, False) for job in query.order_by(ImportJob.created_at.desc(), ImportJob.id).offset((page-1)*page_size).limit(page_size)], total=query.count(), page=page, page_size=page_size)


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


@router.post("/{job_id}/cancel")
def cancel(job_id: UUID, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    with local_lock: job = cancel_job(session, context, str(job_id))
    response.headers["Cache-Control"] = "no-store"
    return job_data(job)


@router.post("/{job_id}/purge")
def purge(job_id: UUID, response: Response, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    with local_lock: job = purge_job(session, context, str(job_id))
    response.headers["Cache-Control"] = "no-store"
    return job_data(job)


@router.get("/{job_id}/results")
def results(job_id: UUID, context=Depends(admin), session: Session = Depends(get_authorized_session)):
    job = get_job(session, context.organization_id, str(job_id))
    output = StringIO(); writer = csv.writer(output)
    writer.writerow(["Row", "Status", "Employee reference", "Errors"])
    for row in job_data(job).get("results", []):
        def safe(value):
            value = str(value)
            return "'" + value if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")) else value
        writer.writerow([row["row"],safe(row["status"]),safe(row.get("employee_reference", "")),safe("; ".join(row["errors"]))])
    return Response("\ufeff" + output.getvalue(), media_type="text/csv", headers={"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff", "Content-Disposition":f'attachment; filename="myhr-import-{job.id}-results.csv"'})
