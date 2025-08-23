# backend/config.py
"""
Configuration settings for the application
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # API Keys
    GEMINI_API_KEY: str = ""
    
    # Model paths
    MODEL_PATH: str = "backend/models/best_model_LogisticRegression_20241201_123456.pkl"
    VECTORIZER_PATH: str = "backend/models/tfidf_vectorizer_20241201_123456.pkl"
    ENCODER_PATH: str = "backend/models/label_encoder_20241201_123456.pkl"
    
    # App settings
    DEBUG: bool = False
    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_FILE_TYPES: list = [".pdf"]
    
    # Job search settings
    MAX_JOB_RESULTS: int = 20
    JOB_SEARCH_TIMEOUT: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()

# Validate critical settings
def validate_settings():
    """Validate that all required settings are present"""
    errors = []
    
    if not settings.GEMINI_API_KEY:
        errors.append("GEMINI_API_KEY is required")
    
    if not os.path.exists(settings.MODEL_PATH):
        errors.append(f"Model file not found: {settings.MODEL_PATH}")
    
    if not os.path.exists(settings.VECTORIZER_PATH):
        errors.append(f"Vectorizer file not found: {settings.VECTORIZER_PATH}")
    
    if not os.path.exists(settings.ENCODER_PATH):
        errors.append(f"Encoder file not found: {settings.ENCODER_PATH}")
    
    if errors:
        raise ValueError("Configuration errors:\n" + "\n".join(errors))

# Validate on import
validate_settings()