import logging
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status

from ..models.use_case import UseCase
from ..schemas.use_case import UseCaseCreate

logger = logging.getLogger(__name__)


class UseCaseService:

    @staticmethod
    def get_all(db: Session) -> List[UseCase]:
        return db.query(UseCase).order_by(UseCase.name.asc()).all()

    @staticmethod
    def get_by_id(db: Session, use_case_id: int) -> UseCase:
        uc = db.query(UseCase).filter(UseCase.id == use_case_id).first()
        if not uc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"UseCase with id={use_case_id} not found.",
            )
        return uc

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[UseCase]:
        return (
            db.query(UseCase)
            .filter(UseCase.name.ilike(name.strip()))
            .first()
        )

    @staticmethod
    def get_or_create(db: Session, name: str) -> UseCase:
        uc = UseCaseService.get_by_name(db, name)
        if uc:
            return uc
        uc = UseCase(name=name.strip())
        try:
            db.add(uc)
            db.commit()
            db.refresh(uc)
        except IntegrityError:
            db.rollback()
            uc = UseCaseService.get_by_name(db, name)
        logger.info("Created use_case id=%d name=%s", uc.id, uc.name)
        return uc

    @staticmethod
    def create(db: Session, data: UseCaseCreate) -> UseCase:
        if UseCaseService.get_by_name(db, data.name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Use Case '{data.name}' already exists.",
            )
        return UseCaseService.get_or_create(db, data.name)

    @staticmethod
    def delete(db: Session, use_case_id: int) -> None:
        uc = UseCaseService.get_by_id(db, use_case_id)
        db.delete(uc)
        db.commit()
        logger.info("Deleted use_case id=%d", use_case_id)
