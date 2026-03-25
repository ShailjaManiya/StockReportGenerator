"""
FastAPI application entry point
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from config import settings
from serve import configure_cors, configure_trusted_hosts
from server import init
from routes.auth import auth_router
from routes.data_feeder import data_feeder_router
from routes.insight_provider import insight_provider_router
from utils.rate_limiter import limiter

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    # debug=settings.DEBUG,
    debug=True,
)

# Add rate limiter state to app
app.state.limiter = limiter

# Add rate limit exception handler
@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """
    Custom handler for rate limit exceeded errors
    """
    response = JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "detail": f"Too many requests. Please try again later. Limit: {exc.detail}",
            "retry_after": getattr(exc, "retry_after", None)
        }
    )
    # Inject rate limit headers if available
    if hasattr(request.state, "view_rate_limit"):
        try:
            response = limiter._inject_headers(
                response,
                request.state.view_rate_limit
            )
        except Exception:
            # If header injection fails, continue without it
            pass
    return response

# Configure middleware
configure_cors(app)
configure_trusted_hosts(app)

# Initialize server (MongoDB connection, etc.)
init(app)

# Include routers
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
# app.include_router(vector_db_router, prefix="/api/v1/vector-db", tags=["Vector DB"])
app.include_router(data_feeder_router, prefix="/api/v1/data-feeder", tags=["DataFeeder"])
app.include_router(insight_provider_router, prefix="/api/v1/data-insight", tags=["InsightProvider"])


@app.get("/")
async def root():
    """Root endpoint"""
    return JSONResponse({
        "message": "MarketFeeder API",
        "version": settings.APP_VERSION,
        "status": "running"
    })


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse({
        "status": "healthy",
        "service": settings.APP_NAME
    })


@app.get("/worker-check")
async def worker_check():
    """Worker safety check endpoint"""
    return JSONResponse({
        "status": "running"
    })


if __name__ == "__main__":
    import uvicorn
    from serve import get_server_config
    
    config = get_server_config()
    uvicorn.run(
        "app:app",
        host=config["host"],
        port=config["port"],
        reload=config["debug"],
    )

