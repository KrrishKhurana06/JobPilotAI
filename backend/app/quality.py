"""Backend quality improvements for JobPilot AI.

Provides consistent error handling, input validation, pagination,
and API response formatting for production readiness.
"""

from typing import Any, Dict, List, Optional, TypeVar, Generic, Type
from functools import wraps
from fastapi import HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
import traceback

# ============================================================
# Error Response Models
# ============================================================

class ErrorDetail(BaseModel):
    """Standard error detail structure."""
    field: Optional[str] = None
    message: str
    code: Optional[str] = None

class APIError(BaseModel):
    """Standard API error response."""
    success: bool = False
    error: str
    error_code: str
    message: str
    path: str
    timestamp: str
    details: Optional[List[ErrorDetail]] = None

T = TypeVar("T")

# ============================================================
# Consistent API Response Model
# ============================================================

class APIResponse(BaseModel, Generic[T]):
    """Standard successful API response."""
    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None  # pagination meta, etc.


# ============================================================
# Exception Handler Middleware
# ============================================================

async def api_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Global exception handler for consistent error responses."""
    
    # Get timestamp
    from datetime import datetime, timezone
    timestamp = datetime.now(timezone.utc).isoformat()
    
    # Determine status code and message
    if isinstance(exc, HTTPException):
        status_code = exc.status_code
        detail = exc.detail
        # Try to parse as our standard format
        try:
            if isinstance(detail, dict) and "message" in detail:
                message = detail["message"]
                code = detail.get("code", "unknown")
                details_list = []
                if "details" in detail:
                    for d in detail["details"]:
                        if isinstance(d, dict):
                            details_list.append(ErrorDetail(
                                field=d.get("field"),
                                message=d.get("message", ""),
                                code=d.get("code")
                            ))
                error = detail.get("error", "error")
            else:
                message = str(detail)
                code = exc.detail if hasattr(exc, 'detail') else "unknown"
                details_list = None
        except Exception:
            status_code = exc.status_code if hasattr(exc, 'status_code') else 500
            message = exc.detail if hasattr(exc, 'detail') else str(exc)
            code = "unknown"
            details_list = None
    else:
        status_code = 500
        message = "Internal server error"
        code = "internal_error"
        details_list = None
    
    # Build standardized error response
    error_response = APIError(
        error=code,
        message=message,
        error_code=f"ERR_{status_code}_{int(time.time())}",
        path=str(request.url.path) if request else "/",
        timestamp=timestamp,
        details=details_list,
    )
    
    return JSONResponse(
        status_code=status_code,
        content=error_response.model_dump(),
        media_type="application/json",
    )


# ============================================================
# Pagination Utility
# ============================================================

class PaginationParams(BaseModel):
    """Standard pagination parameters."""
    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    size: int = Field(default=20, ge=1, le=100, description="Items per page")
    
    @property
    def offset(self) -> int:
        """Calculate offset for SQL query."""
        return (self.page - 1) * self.size
    
    @property
    def limit(self) -> int:
        """Calculate limit for SQL query."""
        return self.size

def paginate_query(
    query,
    pagination: PaginationParams,
    model_type: Type[BaseModel],
) -> Dict[str, Any]:
    """Apply pagination to a SQLAlchemy query and return paginated result.
    
    Args:
        query: SQLAlchemy query object
        pagination: PaginationParams with page and size
        model_type: Pydantic model to parse individual items
    
    Returns:
        Dictionary with paginated results and metadata
    """
    # Count total items
    total = query.count()
    
    # Apply pagination
    items = query.offset(pagination.offset).limit(pagination.limit).all()
    
    # Parse items with Pydantic
    parsed_items = [model_type.model_validate(item) for item in items]
    
    # Calculate pagination metadata
    total_pages = (total + pagination.size - 1) // pagination.size if total > 0 else 0
    has_next = pagination.page < total_pages
    has_prev = pagination.page > 1
    
    return {
        "items": parsed_items,
        "total": total,
        "page": pagination.page,
        "size": pagination.size,
        "total_pages": total_pages,
        "has_next": has_next,
        "has_prev": has_prev,
        "start_index": (pagination.page - 1) * pagination.size + 1 if total > 0 else 0,
        "end_index": min(pagination.page * pagination.size, total) if total > 0 else 0,
    }


# ============================================================
# Request Validation Middleware
# ============================================================

def validate_json_content_type(handler):
    """Decorator to validate that request has JSON content type."""
    @wraps(handler)
    async def wrapper(request: Request, *args, **kwargs):
        content_type = request.headers.get("content-type", "")
        if content_type != "application/json" and not content_type.startswith("application/json"):
            from fastapi import status
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=APIError(
                    error="bad_request",
                    message="Content-Type must be application/json",
                    error_code="ERR_400_JSON_TYPE",
                    path=str(request.url.path),
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    details=[ErrorDetail(message="Content-Type must be application/json")]
                ).model_dump(),
            )
        return await handler(request, *args, **kwargs)
    return wrapper


def parse_json_body(handler):
    """Decorator to parse and validate JSON request body with Pydantic."""
    @wraps(handler)
    async def wrapper(request: Request, *args, **kwargs):
        try:
            body = await request.json()
        except Exception:
            from fastapi import status
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=APIError(
                    error="bad_request",
                    message="Invalid JSON body",
                    error_code="ERR_400_INVALID_JSON",
                    path=str(request.url.path),
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    details=[ErrorDetail(message="Invalid JSON body")]
                ).model_dump(),
            )
        return await handler(request, body, *args, **kwargs)
    return wrapper


# ============================================================
# Response Formatting Middleware
# ============================================================

def api_response(handler):
    """Decorator to format all responses through APIResponse model."""
    @wraps(handler)
    async def wrapper(*args, **kwargs):
        result = await handler(*args, **kwargs)
        
        # If already an APIResponse, return as-is
        if isinstance(result, APIResponse):
            return result
        
        # If it's a dict, try to wrap it
        if isinstance(result, dict):
            # Check if it looks like an error response
            if "error" in result and "success" not in result:
                # It's an error response - convert to APIError
                from fastapi import status
                return JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content=APIError(
                        error="internal_error",
                        message="Unexpected error response format",
                        error_code="ERR_500_FORMAT",
                        path="/api/unknown",
                        timestamp=datetime.now(timezone.utc).isoformat(),
                    ).model_dump(),
                )
            
            # Wrap as success response
            return APIResponse(data=result)
        
        # If it's already a successful response type, wrap it
        return APIResponse(data=result)
    
    return wrapper


# ============================================================
# Query Optimization Helper
# ============================================================

def execute_query_with_retry(
    db_session,
    query,
    max_retries: int = 3,
    delay: float = 0.1,
) -> Any:
    """Execute a SQLAlchemy query with retry logic for transient errors.
    
    Args:
        db_session: SQLAlchemy session
        query: SQLAlchemy query object
        max_retries: Maximum number of retry attempts
        delay: Delay in seconds between retries
    
    Returns:
        Query result
    
    Raises:
        Exception: If all retries are exhausted
    """
    last_exception = None
    
    for attempt in range(max_retries):
        try:
            result = query.execute()
            return result
        except Exception as e:
            last_exception = e
            # Check if it's a transient error (database locked, etc.)
            error_str = str(e).lower()
            if any(keyword in error_str for keyword in ["locked", "busy", "timeout"]):
                import time
                time.sleep(delay * (attempt + 1))  # Exponential backoff attempt
                continue
            # For non-transient errors, re-raise immediately
            raise
    
    # All retries exhausted
    raise last_exception


# Export useful symbols
__all__ = [
    "APIError",
    "APIResponse",
    "ErrorDetail",
    "api_exception_handler",
    "pagination_params",
    "PaginationParams",
    "paginate_query",
    "validate_json_content_type",
    "parse_json_body",
    "api_response",
    "execute_query_with_retry",
]