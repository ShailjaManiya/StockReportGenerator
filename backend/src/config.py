"""
Configuration module for loading environment variables and settings
"""
import os
from typing import Any, Dict, Type
from functools import lru_cache


# Environment variable mapping with types and defaults
ENV_MAPS: Dict[str, Dict[str, Any]] = {
    # Application
    "APP_NAME": {
        "type": str,
        "default": "MarketFeeder API",
        "required": False
    },
    "APP_VERSION": {
        "type": str,
        "default": "1.0.0",
        "required": False
    },
    "DEBUG": {
        "type": bool,
        "default": False,
        "required": False
    },
    # Server
    "HOST": {
        "type": str,
        "default": "0.0.0.0",
        "required": False
    },
    "PORT": {
        "type": int,
        "default": 8000,
        "required": False
    },
    # MongoDB
    "MONGODB_URL": {
        "type": str,
        "default": "mongodb://localhost:27017",
        "required": False
    },
    "MONGODB_DB_NAME": {
        "type": str,
        "default": "marketfeeder",
        "required": False
    },
    # Security
    "SECRET_KEY": {
        "type": str,
        "default": "your-secret-key-change-in-production",
        "required": False
    },
    "ALGORITHM": {
        "type": str,
        "default": "HS256",
        "required": False
    },
    "ACCESS_TOKEN_EXPIRE_MINUTES": {
        "type": int,
        "default": 30,
        "required": False
    },
    # Password Hashing
    "SALT_LENGTH": {
        "type": int,
        "default": 32,
        "required": False
    },
    # OpenAI
    "OPENAI_API_KEY": {
        "type": str,
        "default": "",
        "required": False
    },
    "OPENAI_EMBEDDING_MODEL": {
        "type": str,
        "default": "text-embedding-3-small",
        "required": False
    },
    # Stock Data APIs
    "ALPHA_VANTAGE_API_KEY": {
        "type": str,
        "default": "",
        "required": False
    },
    "SERPER_API_KEY": {
        "type": str,
        "default": "",
        "required": False
    },
    # ChromaDB
    "CHROMA_DB_PATH": {
        "type": str,
        "default": "./chroma_db",
        "required": False
    },
    "CHROMA_COLLECTION_NAME": {
        "type": str,
        "default": "marketfeeder_documents",
        "required": False
    },
    # Document Processing
    "CHUNK_SIZE": {
        "type": int,
        "default": 1000,
        "required": False
    },
    "CHUNK_OVERLAP": {
        "type": int,
        "default": 200,
        "required": False
    },
    # Rate Limiting
    "RATE_LIMIT_ENABLED": {
        "type": bool,
        "default": True,
        "required": False
    },
    "RATE_LIMIT_PER_MINUTE": {
        "type": int,
        "default": 60,
        "required": False
    },
    "RATE_LIMIT_AUTH_PER_MINUTE": {
        "type": int,
        "default": 10,
        "required": False
    },
    "RATE_LIMIT_ANALYZE_PER_MINUTE": {
        "type": int,
        "default": 5,
        "required": False
    },
    "RATE_LIMIT_UPLOAD_PER_MINUTE": {
        "type": int,
        "default": 10,
        "required": False
    },
}


def _convert_type(value: str, target_type: Type) -> Any:
    """Convert string value to target type"""
    if target_type == bool:
        return value.lower() in ("true", "1", "yes", "on")
    return target_type(value)


def _load_env_var(key: str, env_map: Dict[str, Any]) -> Any:
    """Load environment variable with type conversion"""
    env_value = os.environ.get(key)
    
    if env_value is None:
        if env_map.get("required", False):
            raise ValueError(f"Required environment variable {key} is not set")
        return env_map.get("default")
    
    target_type = env_map.get("type", str)
    return _convert_type(env_value, target_type)


class Settings:
    """Application settings loaded from environment variables"""
    
    def __init__(self):
        """Initialize settings from environment variables"""
        # Load .env file if it exists
        self._load_env_file()
        
        # Load all environment variables from ENV_MAPS
        for key, env_map in ENV_MAPS.items():
            value = _load_env_var(key, env_map)
            setattr(self, key, value)
        
        # Override ChromaDB path for Vercel environment
        if os.environ.get("VERCEL"):
            self.CHROMA_DB_PATH = "/tmp/chroma_db"
    
    def _load_env_file(self):
        """Load environment variables from .env file"""
        # Try multiple possible locations for .env file
        possible_paths = [
            os.path.join(os.path.dirname(__file__), "..", ".env"),  # backend/.env
            os.path.join(os.path.dirname(__file__), "..", "..", ".env"),  # root/.env
            os.path.abspath(os.path.join(os.getcwd(), ".env")),  # current directory
        ]
        
        for env_file_path in possible_paths:
            env_file_path = os.path.abspath(env_file_path)
            if os.path.exists(env_file_path):
                with open(env_file_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, value = line.split("=", 1)
                            key = key.strip()
                            value = value.strip().strip('"').strip("'")
                            # Only set if not already in environment
                            if key not in os.environ:
                                os.environ[key] = value
                break


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Global settings instance
settings = get_settings()

