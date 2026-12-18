from typing import Literal
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse
from backend.app.models.schemas import CaseCreate, CaseUpdate
from backend.app.services.cases import (
    build_case_report,
    create_case,
    delete_case,
    get_case,
    list_cases,
    render_case_report_markdown,
    update_case,
)

router = APIRouter(prefix="/api/cases", tags=["Investigations"])

@router.get("")
def get_cases():
    cases = list_cases()
    return {"cases": cases, "count": len(cases)}

@router.post("", status_code=201)
def post_case(payload: CaseCreate):
    return create_case(payload.title, payload.notes)

@router.get("/{case_id}")
def get_case_detail(case_id: int):
    case = get_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    return case

@router.patch("/{case_id}")
def patch_case(case_id: int, payload: CaseUpdate):
    changes = payload.model_dump(exclude_unset=True)
    try:
        case = update_case(case_id, changes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    return case

@router.delete("/{case_id}", status_code=204)
def remove_case(case_id: int):
    if not delete_case(case_id):
        raise HTTPException(status_code=404, detail="Case not found.")
    return None

@router.get("/{case_id}/report")
def case_report(
    case_id: int,
    format: Literal["json", "markdown"] = Query(default="json"),
):
    report = build_case_report(case_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    if format == "markdown":
        return PlainTextResponse(
            render_case_report_markdown(report),
            media_type="text/markdown; charset=utf-8",
        )
    return report
