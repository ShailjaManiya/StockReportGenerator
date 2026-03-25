"""
Server configuration module
Contains all server-related configurations and middleware
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import logging

from config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def configure_cors(app: FastAPI):
    """Configure CORS middleware"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"], 
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # if settings.DEBUG else [],
    logger.info("CORS middleware configured")


def configure_trusted_hosts(app: FastAPI):
    """Configure trusted hosts middleware"""
    if not settings.DEBUG:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["*"]  # Configure with specific hosts in production
        )
        logger.info("Trusted hosts middleware configured")


def get_server_config():
    """Get server configuration"""
    return {
        "host": settings.HOST,
        "port": settings.PORT,
        "debug": settings.DEBUG,
    }

