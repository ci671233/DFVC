from pydantic_settings import BaseSettings
from typing import Optional, List
import os

class Settings(BaseSettings):
    # App
    app_name: str = "DFVC Platform"
    debug: bool = False
    
    # Database
    database_url: str = "postgresql://dfvc_user:dfvc_password@localhost:5432/dfvc"
    redis_url: str = "redis://localhost:6379"
    
    # Security
    secret_key: str = "your-secret-key-here"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Model Hub
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    cohere_api_key: Optional[str] = None
    
    # Embedding
    embedding_model: str = "BAAI/bge-m3"
    embedding_device: str = "cpu"
    
    # Guards
    query_timeout_ms: int = 8000
    row_limit: int = 1000
    max_groupby_dims: int = 3
    default_hops: int = 4
    
    # Embed
    embed_key_rotation: bool = True
    allowed_embed_origins: List[str] = ["localhost:3000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings() 