"""
Rate limiting utilities using slowapi
"""
from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
import logging

from config import settings

logger = logging.getLogger(__name__)

# Create rate limiter instance
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"] if settings.RATE_LIMIT_ENABLED else [],
    storage_uri="memory://",  # In-memory storage (can be changed to Redis for distributed systems)
)


def get_rate_limit_key(request: Request) -> str:
    """
    Get rate limit key based on user authentication or IP address
    
    Priority:
    1. Authenticated user ID (if available)
    2. IP address
    """
    # Try to get user ID from request state (set by auth middleware)
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"user:{user_id}"
    
    # Fallback to IP address
    return get_remote_address(request)


# Custom key function for authenticated users
def get_user_rate_limit_key(request: Request) -> str:
    """Get rate limit key for authenticated endpoints"""
    return get_rate_limit_key(request)


# Rate limit decorators for different endpoint types
def get_auth_rate_limit():
    """Rate limit for authentication endpoints (login, register)"""
    if not settings.RATE_LIMIT_ENABLED:
        return lambda func: func  # No-op decorator if rate limiting is disabled
    
    return limiter.limit(f"{settings.RATE_LIMIT_AUTH_PER_MINUTE}/minute", key_func=get_remote_address)


def get_analyze_rate_limit():
    """Rate limit for stock analysis endpoint"""
    if not settings.RATE_LIMIT_ENABLED:
        return lambda func: func
    
    return limiter.limit(f"{settings.RATE_LIMIT_ANALYZE_PER_MINUTE}/minute", key_func=get_user_rate_limit_key)


def get_upload_rate_limit():
    """Rate limit for document upload endpoint"""
    if not settings.RATE_LIMIT_ENABLED:
        return lambda func: func
    
    return limiter.limit(f"{settings.RATE_LIMIT_UPLOAD_PER_MINUTE}/minute", key_func=get_user_rate_limit_key)


def get_default_rate_limit():
    """Default rate limit for general endpoints"""
    if not settings.RATE_LIMIT_ENABLED:
        return lambda func: func
    
    return limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute", key_func=get_user_rate_limit_key)

