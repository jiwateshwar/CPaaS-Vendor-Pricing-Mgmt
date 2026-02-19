from fastapi import APIRouter
from .vendors import router as vendors_router
from .countries import router as countries_router
from .use_cases import router as use_cases_router
from .quotes import router as quotes_router
from .analysis import router as analysis_router
from .dashboard import router as dashboard_router

api_router = APIRouter()
api_router.include_router(vendors_router, prefix="/vendors", tags=["Vendors"])
api_router.include_router(countries_router, prefix="/countries", tags=["Countries"])
api_router.include_router(use_cases_router, prefix="/use-cases", tags=["Use Cases"])
api_router.include_router(quotes_router, prefix="/quotes", tags=["Quotes"])
api_router.include_router(analysis_router, prefix="/analysis", tags=["Analysis"])
api_router.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
