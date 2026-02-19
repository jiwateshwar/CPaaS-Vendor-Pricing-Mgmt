from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...api.deps import get_db
from ...schemas.country import (
    CountryCreate, CountryResponse, CountryAliasResponse,
    ResolveCountryMappingRequest, CountrySuggestion,
)
from ...services.country_service import CountryService

router = APIRouter()


@router.get("", response_model=List[CountryResponse])
def list_countries(db: Session = Depends(get_db)):
    """List all countries with their aliases."""
    return CountryService.get_all(db)


@router.get("/aliases", response_model=List[CountryAliasResponse])
def list_aliases(db: Session = Depends(get_db)):
    """List all country aliases."""
    return CountryService.get_all_aliases(db)


@router.get("/suggestions", response_model=List[CountrySuggestion])
def get_suggestions(
    q: str = Query(..., min_length=1, description="Raw country name to match"),
    db: Session = Depends(get_db),
):
    """Get fuzzy-match suggestions for an unrecognized country name."""
    return CountryService.get_suggestions(db, q)


@router.get("/{country_id}", response_model=CountryResponse)
def get_country(country_id: int, db: Session = Depends(get_db)):
    return CountryService.get_by_id(db, country_id)


@router.post("", response_model=CountryResponse, status_code=201)
def create_country(data: CountryCreate, db: Session = Depends(get_db)):
    return CountryService.create(db, data)


@router.post("/resolve-mapping", response_model=CountryAliasResponse, status_code=201)
def resolve_mapping(
    data: ResolveCountryMappingRequest, db: Session = Depends(get_db)
):
    """Permanently store alias_name → country mapping."""
    return CountryService.add_alias(db, data.alias_name, data.country_id)
