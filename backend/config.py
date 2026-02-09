"""
Configuration settings for Ultra Doc-Intelligence System
Uses OpenRouter API for LLM access
"""
import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # OpenRouter Configuration
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    
    # Model Configuration
    embedding_model: str = "text-embedding-3-small"
    generation_model: str = "stepfun/step-3.5-flash:free"
    
    # Vector Storage Configuration
    chroma_persist_dir: str = "./chroma_db"
    
    # Guardrail Thresholds (lowered for better matching)
    similarity_threshold: float = 0.2
    confidence_threshold: float = 0.2
    
    # Chunking Configuration
    chunk_size: int = 500  # tokens
    chunk_overlap: int = 100  # tokens
    
    # Retrieval Configuration
    top_k_chunks: int = 3  # Reduced for faster responses
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
