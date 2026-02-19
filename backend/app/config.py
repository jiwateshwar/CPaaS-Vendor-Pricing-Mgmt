from pydantic_settings import BaseSettings
from typing import List
import json


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://cpaas_user:cpaas_password@localhost:5432/cpaas_db"
    SECRET_KEY: str = "change-this-to-a-secure-random-string"
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "CPaaS Vendor Cost Intelligence Platform"
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
