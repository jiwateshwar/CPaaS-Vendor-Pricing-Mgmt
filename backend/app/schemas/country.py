from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime


class CountryCreate(BaseModel):
    normalized_name: str = Field(..., min_length=1, max_length=255)

    @field_validator("normalized_name")
    @classmethod
    def normalize(cls, v: str) -> str:
        return v.strip().title()


class CountryAliasResponse(BaseModel):
    id: int
    alias_name: str
    country_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CountryResponse(BaseModel):
    id: int
    normalized_name: str
    created_at: datetime
    aliases: List[CountryAliasResponse] = []

    model_config = {"from_attributes": True}


class ResolveCountryMappingRequest(BaseModel):
    alias_name: str = Field(..., description="The unrecognized country name from upload")
    country_id: int = Field(..., description="ID of the matched/selected country")


class CountrySuggestion(BaseModel):
    country_id: int
    normalized_name: str
    score: float


class CountryMappingIssue(BaseModel):
    raw_name: str
    suggestions: List[CountrySuggestion]
