from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "多组学癌症辅助诊断系统"
    DEBUG: bool = True
    
    SECRET_KEY: str = "your-secret-key-change-in-production-123456789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    
    DATABASE_URL: str = "sqlite:///./multiomics.db"
    
    UPLOAD_DIR: str = "./uploads"
    RESULTS_DIR: str = "./results"
    LOGS_DIR: str = "./logs"
    
    MAX_RETRY_TIMES: int = 3
    RETRY_DELAY_SECONDS: int = 5
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
