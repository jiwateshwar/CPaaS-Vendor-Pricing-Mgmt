from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...api.deps import get_db
from ...schemas.vendor import VendorCreate, VendorUpdate, VendorResponse, VendorListResponse
from ...services.vendor_service import VendorService

router = APIRouter()


@router.get("", response_model=VendorListResponse)
def list_vendors(
    active_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    """List all vendors, optionally filtered to active only."""
    vendors = VendorService.get_all(db, active_only=active_only)
    return VendorListResponse(items=vendors, total=len(vendors))


@router.get("/{vendor_id}", response_model=VendorResponse)
def get_vendor(vendor_id: int, db: Session = Depends(get_db)):
    return VendorService.get_by_id(db, vendor_id)


@router.post("", response_model=VendorResponse, status_code=201)
def create_vendor(data: VendorCreate, db: Session = Depends(get_db)):
    """Register a new vendor."""
    return VendorService.create(db, data)


@router.put("/{vendor_id}", response_model=VendorResponse)
def update_vendor(
    vendor_id: int, data: VendorUpdate, db: Session = Depends(get_db)
):
    """Update vendor details (name, code, priority, active status)."""
    return VendorService.update(db, vendor_id, data)


@router.delete("/{vendor_id}", status_code=204)
def delete_vendor(vendor_id: int, db: Session = Depends(get_db)):
    VendorService.delete(db, vendor_id)


@router.patch("/{vendor_id}/priority", response_model=VendorResponse)
def update_priority(
    vendor_id: int,
    priority: int = Query(..., ge=1, le=999),
    db: Session = Depends(get_db),
):
    """Update just the priority of a vendor."""
    from ...schemas.vendor import VendorUpdate
    return VendorService.update(db, vendor_id, VendorUpdate(priority=priority))
