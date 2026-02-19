from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


class VendorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Vendor display name")
    code: str = Field(..., min_length=1, max_length=50, description="Unique vendor code")
    priority: int = Field(default=99, ge=1, le=999, description="Lower number = higher priority")
    active: bool = Field(default=True)

    @field_validator("code")
    @classmethod
    def code_uppercase(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("name")
    @classmethod
    def name_strip(cls, v: str) -> str:
        return v.strip()


class VendorUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    priority: Optional[int] = Field(None, ge=1, le=999)
    active: Optional[bool] = None

    @field_validator("code")
    @classmethod
    def code_uppercase(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().upper() if v else v


class VendorResponse(BaseModel):
    id: int
    name: str
    code: str
    priority: int
    active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class VendorListResponse(BaseModel):
    items: list[VendorResponse]
    total: int
