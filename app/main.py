from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.config import settings
from app.db.session import get_db
from app.schemas.common import ErrorResponse, ErrorDetail

# Import routers
from app.routers import auth, books, loans, favorites, notify, admin

# Create FastAPI app
app = FastAPI(
    title="Library Management System API",
    description="A complete library management system with JWT auth, role-based access, and comprehensive book/loan management",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# Configure CORS
if settings.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Global exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=ErrorDetail(
                code=exc.detail.get("code", "HTTP_ERROR") if isinstance(exc.detail, dict) else "HTTP_ERROR",
                message=exc.detail.get("message", str(exc.detail)) if isinstance(exc.detail, dict) else str(exc.detail),
                details=exc.detail.get("details", {}) if isinstance(exc.detail, dict) else {}
            )
        ).dict()
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error=ErrorDetail(
                code="INTERNAL_SERVER_ERROR",
                message="An internal server error occurred",
                details={"error": str(exc)} if settings.DEBUG else {}
            )
        ).dict()
    )

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(books.router, prefix="/books", tags=["Books"])
app.include_router(loans.router, prefix="/loans", tags=["Loans"])
app.include_router(favorites.router, prefix="", tags=["Favorites"])
app.include_router(notify.router, prefix="", tags=["Notifications"])
app.include_router(admin.router, prefix="/admin", tags=["Admin"])

# Health check endpoint
@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint to verify API and database are working"""
    try:
        # Try to execute a simple query
        db.execute("SELECT 1")
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "database": "connected",
            "debug_mode": settings.DEBUG
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="SERVICE_UNAVAILABLE",
                    message="Database connection failed",
                    details={"error": str(e)} if settings.DEBUG else {}
                )
            ).dict()
        )

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Library Management System API",
        "version": "1.0.0",
        "docs": "/docs",
        "health_check": "/health",
        "endpoints": {
            "auth": "/auth",
            "books": "/books",
            "loans": "/loans",
            "favorites": "/me/favorites",
            "notifications": "/me/notifies",
            "admin": "/admin"
        }
    }

# Custom 404 handler
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content=ErrorResponse(
            error=ErrorDetail(
                code="NOT_FOUND",
                message=f"Endpoint {request.url.path} not found",
                details={
                    "method": request.method,
                    "available_endpoints": [
                        "/auth/register",
                        "/auth/login",
                        "/auth/me",
                        "/books",
                        "/books/{id}",
                        "/me/loans",
                        "/me/favorites",
                        "/me/notifies",
                        "/admin/books",
                        "/admin/loans",
                        "/admin/users",
                        "/docs",
                        "/health"
                    ]
                }
            )
        ).dict()
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info"
    )