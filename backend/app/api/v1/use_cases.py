from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...api.deps import get_db
from ...schemas.use_case import UseCaseCreate, UseCaseResponse
from ...services.use_case_service import UseCaseService

router = APIRouter()


@router.get("", response_model=List[UseCaseResponse])
def list_use_cases(db: Session = Depends(get_db)):
    return UseCaseService.get_all(db)


@router.get("/{use_case_id}", response_model=UseCaseResponse)
def get_use_case(use_case_id: int, db: Session = Depends(get_db)):
    return UseCaseService.get_by_id(db, use_case_id)


@router.post("", response_model=UseCaseResponse, status_code=201)
def create_use_case(data: UseCaseCreate, db: Session = Depends(get_db)):
    return UseCaseService.create(db, data)


@router.delete("/{use_case_id}", status_code=204)
def delete_use_case(use_case_id: int, db: Session = Depends(get_db)):
    UseCaseService.delete(db, use_case_id)
