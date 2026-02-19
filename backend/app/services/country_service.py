import logging
from typing import List, Optional, Dict, Tuple
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status

from ..models.country import Country, CountryAlias
from ..schemas.country import CountryCreate, CountrySuggestion
from ..utils.country_normalizer import (
    find_country_suggestions,
    normalize_country_name,
    is_exact_match,
)

logger = logging.getLogger(__name__)


class CountryService:

    @staticmethod
    def get_all(db: Session) -> List[Country]:
        return db.query(Country).order_by(Country.normalized_name.asc()).all()

    @staticmethod
    def get_by_id(db: Session, country_id: int) -> Country:
        country = db.query(Country).filter(Country.id == country_id).first()
        if not country:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Country with id={country_id} not found.",
            )
        return country

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Country]:
        normalized = normalize_country_name(name)
        return (
            db.query(Country)
            .filter(Country.normalized_name.ilike(normalized))
            .first()
        )

    @staticmethod
    def get_by_alias(db: Session, alias: str) -> Optional[Country]:
        alias_lower = alias.strip().lower()
        alias_obj = (
            db.query(CountryAlias)
            .filter(CountryAlias.alias_name.ilike(alias_lower))
            .first()
        )
        if alias_obj:
            return alias_obj.country
        return None

    @staticmethod
    def resolve_country_name(db: Session, raw_name: str) -> Optional[Country]:
        """
        Attempt to resolve a raw country name to a known Country.
        Checks: exact name match, then alias match.
        Returns None if no match found (requires user resolution).
        """
        if not raw_name or not raw_name.strip():
            return None

        # 1. Check by normalized name
        country = CountryService.get_by_name(db, raw_name)
        if country:
            return country

        # 2. Check aliases
        country = CountryService.get_by_alias(db, raw_name)
        if country:
            return country

        return None

    @staticmethod
    def get_suggestions(
        db: Session, raw_name: str, top_n: int = 5
    ) -> List[CountrySuggestion]:
        """Return fuzzy-match suggestions for an unrecognized country name."""
        countries = CountryService.get_all(db)
        known_names = [c.normalized_name for c in countries]
        raw_suggestions = find_country_suggestions(raw_name, known_names, top_n=top_n)

        result = []
        for name, score in raw_suggestions:
            country = CountryService.get_by_name(db, name)
            if country:
                result.append(
                    CountrySuggestion(
                        country_id=country.id,
                        normalized_name=country.normalized_name,
                        score=round(score, 3),
                    )
                )
        return result

    @staticmethod
    def create(db: Session, data: CountryCreate) -> Country:
        if CountryService.get_by_name(db, data.normalized_name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Country '{data.normalized_name}' already exists.",
            )
        country = Country(normalized_name=data.normalized_name)
        db.add(country)
        db.commit()
        db.refresh(country)
        logger.info("Created country id=%d name=%s", country.id, country.normalized_name)
        return country

    @staticmethod
    def add_alias(db: Session, alias_name: str, country_id: int) -> CountryAlias:
        """Permanently store a mapping: alias_name → country_id."""
        existing = (
            db.query(CountryAlias)
            .filter(CountryAlias.alias_name.ilike(alias_name.strip()))
            .first()
        )
        if existing:
            if existing.country_id != country_id:
                existing.country_id = country_id
                db.commit()
                db.refresh(existing)
            return existing

        alias = CountryAlias(
            alias_name=alias_name.strip().lower(),
            country_id=country_id,
        )
        try:
            db.add(alias)
            db.commit()
            db.refresh(alias)
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Alias '{alias_name}' already mapped.",
            )
        logger.info(
            "Added country alias '%s' → country_id=%d", alias_name, country_id
        )
        return alias

    @staticmethod
    def get_all_aliases(db: Session) -> List[CountryAlias]:
        return db.query(CountryAlias).order_by(CountryAlias.alias_name.asc()).all()
