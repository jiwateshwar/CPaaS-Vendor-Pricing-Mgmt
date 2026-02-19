from typing import Dict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...api.deps import get_db
from ...schemas.quote import AnalysisRequest
from ...services.analysis_service import AnalysisService

router = APIRouter()


@router.post("/run", response_model=Dict)
def run_analysis(
    request: AnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Run cost analysis for selected vendors, countries, and use cases.

    Returns per-country, per-use-case best vendor selection with full comparison.
    """
    return AnalysisService.run(
        db,
        country_ids=request.country_ids,
        use_case_ids=request.use_case_ids,
        vendor_ids=request.vendor_ids,
    )
