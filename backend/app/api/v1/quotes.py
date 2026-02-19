import logging
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session

from ...api.deps import get_db
from ...schemas.quote import (
    QuoteResponse, QuoteUploadSessionResponse,
    ResolveCountriesRequest, ConfirmUploadRequest,
)
from ...services.quote_service import QuoteService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=List[Dict])
def list_quotes(
    vendor_id: Optional[int] = None,
    country_id: Optional[int] = None,
    use_case_id: Optional[int] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    """List quotes with optional filters."""
    quotes = QuoteService.get_quotes(
        db,
        vendor_id=vendor_id,
        country_id=country_id,
        use_case_id=use_case_id,
        active_only=active_only,
    )
    result = []
    for q in quotes:
        result.append(
            {
                "id": q.id,
                "vendor_id": q.vendor_id,
                "vendor_name": q.vendor.name if q.vendor else None,
                "country_id": q.country_id,
                "country_name": q.country.normalized_name if q.country else None,
                "use_case_id": q.use_case_id,
                "use_case_name": q.use_case.name if q.use_case else None,
                "quote_date": q.quote_date.isoformat(),
                "setup_fee": float(q.setup_fee),
                "monthly_fee": float(q.monthly_fee),
                "mt_fee": float(q.mt_fee),
                "mo_fee": float(q.mo_fee),
                "total_annual_cost": round(q.total_annual_cost, 2),
                "remarks": q.remarks,
                "active": q.active,
            }
        )
    return result


@router.post("/upload", response_model=Dict)
async def upload_quotes(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Step 1: Upload Excel file. Returns session ID and any issues to resolve.
    Accepted format: .xlsx / .xls
    """
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .xlsx and .xls files are accepted.",
        )
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    try:
        result = QuoteService.initiate_upload(db, content)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return result


@router.get("/upload/{session_id}/status", response_model=Dict)
def get_upload_status(session_id: str, db: Session = Depends(get_db)):
    """Get current status of an upload session."""
    return QuoteService.get_session_status(db, session_id)


@router.post("/upload/{session_id}/resolve-countries", response_model=Dict)
def resolve_countries(
    session_id: str,
    data: ResolveCountriesRequest,
    db: Session = Depends(get_db),
):
    """
    Step 2: Submit country name resolutions and optionally set vendor.
    Returns missing historical countries (if any) for user decision.
    """
    resolutions = [r.model_dump() for r in data.resolutions]
    return QuoteService.resolve_countries(
        db, session_id, resolutions, data.vendor_id
    )


@router.post("/upload/{session_id}/confirm", response_model=Dict)
def confirm_upload(
    session_id: str,
    data: ConfirmUploadRequest,
    db: Session = Depends(get_db),
):
    """
    Step 3: Confirm upload. Optionally supply decisions on missing historical countries.
    Saves all quotes to the database.
    """
    decisions = [d.model_dump() for d in data.missing_country_decisions]
    return QuoteService.confirm_upload(db, session_id, decisions)
