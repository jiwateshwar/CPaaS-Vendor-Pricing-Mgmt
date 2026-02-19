from typing import Dict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...api.deps import get_db
from ...services.analysis_service import AnalysisService

router = APIRouter()


@router.get("/stats", response_model=Dict)
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get high-level stats for the dashboard."""
    return AnalysisService.get_dashboard_stats(db)
