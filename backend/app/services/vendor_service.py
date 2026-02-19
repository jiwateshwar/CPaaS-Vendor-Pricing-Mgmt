import logging
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status

from ..models.vendor import Vendor
from ..schemas.vendor import VendorCreate, VendorUpdate

logger = logging.getLogger(__name__)


class VendorService:

    @staticmethod
    def get_all(db: Session, active_only: bool = False) -> List[Vendor]:
        query = db.query(Vendor)
        if active_only:
            query = query.filter(Vendor.active == True)
        return query.order_by(Vendor.priority.asc(), Vendor.name.asc()).all()

    @staticmethod
    def get_by_id(db: Session, vendor_id: int) -> Vendor:
        vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
        if not vendor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Vendor with id={vendor_id} not found.",
            )
        return vendor

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Vendor]:
        return (
            db.query(Vendor)
            .filter(Vendor.name.ilike(name.strip()))
            .first()
        )

    @staticmethod
    def get_by_code(db: Session, code: str) -> Optional[Vendor]:
        return (
            db.query(Vendor)
            .filter(Vendor.code == code.strip().upper())
            .first()
        )

    @staticmethod
    def create(db: Session, data: VendorCreate) -> Vendor:
        if VendorService.get_by_name(db, data.name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vendor with name '{data.name}' already exists.",
            )
        if VendorService.get_by_code(db, data.code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vendor with code '{data.code}' already exists.",
            )
        vendor = Vendor(**data.model_dump())
        try:
            db.add(vendor)
            db.commit()
            db.refresh(vendor)
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Vendor with this name or code already exists.",
            )
        logger.info("Created vendor id=%d name=%s", vendor.id, vendor.name)
        return vendor

    @staticmethod
    def update(db: Session, vendor_id: int, data: VendorUpdate) -> Vendor:
        vendor = VendorService.get_by_id(db, vendor_id)
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(vendor, field, value)
        try:
            db.commit()
            db.refresh(vendor)
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A vendor with the same name or code already exists.",
            )
        logger.info("Updated vendor id=%d", vendor_id)
        return vendor

    @staticmethod
    def delete(db: Session, vendor_id: int) -> None:
        vendor = VendorService.get_by_id(db, vendor_id)
        db.delete(vendor)
        db.commit()
        logger.info("Deleted vendor id=%d", vendor_id)

    @staticmethod
    def detect_vendor_from_name(db: Session, raw_name: str) -> Optional[Vendor]:
        """Try to detect a vendor by an exact or case-insensitive match on name."""
        if not raw_name:
            return None
        return VendorService.get_by_name(db, raw_name)
