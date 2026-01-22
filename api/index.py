"""
FastAPI Application with Response Validation Guard
This is the main application that demonstrates the Context-Aware API Documentation Guard
"""
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import List
import os

from api.middleware import ResponseValidationMiddleware, DetailedResponseValidationMiddleware
from api.cache import CacheManager, cached
from api.database import DatabasePool
from api.monitoring import PerformanceMonitor, PerformanceMonitoringMiddleware
from schemas.models import (
    User, UserCreate, UserRole,
    Product, ProductList,
    HealthCheck, ErrorDetail
)


# Initialize FastAPI app with lifespan for resource management
from contextlib import asynccontextmanager

# Global instances
cache_manager = None
db_pool = None
perf_monitor = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown"""
    global cache_manager, db_pool, perf_monitor
    
    # Startup
    print("🚀 Starting API application...")
    
    # Initialize cache
    redis_url = os.getenv("REDIS_URL")
    cache_manager = CacheManager(redis_url=redis_url)
    app.state.cache = cache_manager
    
    # Initialize database pool
    db_pool = DatabasePool(
        database_url=os.getenv("DATABASE_URL"),
        min_size=5,
        max_size=20
    )
    await db_pool.initialize()
    app.state.db = db_pool
    
    # Initialize performance monitor
    perf_monitor = PerformanceMonitor(max_history=5000)
    app.state.monitor = perf_monitor
    
    print("✓ Application started successfully")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down application...")
    if db_pool:
        await db_pool.close()
    print("✓ Application shutdown complete")

app = FastAPI(
    title="API Documentation Guard Demo",
    description="FastAPI app with automatic schema drift detection",
    version="1.0.0",
    lifespan=lifespan
)

# Add the validation middleware
# You can configure the alert URL via environment variable
ALERT_URL = os.getenv("ALERT_URL", "http://localhost:3000/api/alerts/notify")

# Add performance monitoring middleware
# Note: perf_monitor will be initialized during lifespan, middleware will use app.state.monitor
app.add_middleware(PerformanceMonitoringMiddleware)

# Then add validation middleware
app.add_middleware(
    DetailedResponseValidationMiddleware,
    alert_url=ALERT_URL,
    enable_logging=True
)


# In-memory storage for demo purposes
users_db = []
products_db = [
    {
        "id": 1,
        "name": "Laptop",
        "description": "High-performance laptop",
        "price": 999.99,
        "stock": 15,
        "category": "Electronics",
        "is_available": True
    },
    {
        "id": 2,
        "name": "Mouse",
        "description": "Wireless mouse",
        "price": 29.99,
        "stock": 50,
        "category": "Accessories",
        "is_available": True
    }
]


@app.get("/", response_model=HealthCheck)
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow(),
        "version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "development")
    }


@app.get("/api/users", response_model=List[User])
async def get_users():
    """
    Get all users - This endpoint has correct response_model
    """
    return users_db


@app.get("/api/users/{user_id}", response_model=User)
async def get_user(user_id: int):
    """Get a specific user by ID"""
    user = next((u for u in users_db if u["id"] == user_id), None)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )
    return user


@app.post("/api/users", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(user_data: UserCreate):
    """
    Create a new user - Returns properly structured response
    """
    new_user = {
        "id": len(users_db) + 1,
        "username": user_data.username,
        "email": user_data.email,
        "role": user_data.role,
        "is_active": True,
        "created_at": datetime.utcnow()
    }
    users_db.append(new_user)
    return new_user


@app.get("/api/users/broken", response_model=User)
async def get_broken_user():
    """
    INTENTIONALLY BROKEN ENDPOINT
    This demonstrates schema drift detection.
    The response_model says User, but we return incomplete data.
    """
    # Missing required fields: email, created_at
    # This will trigger the validation guard!
    return {
        "id": 999,
        "username": "broken_user",
        "role": "admin",
        "is_active": True,
        # Missing: email, created_at
        "extra_field": "This shouldn't be here"  # Extra field
    }


@app.get("/api/products", response_model=ProductList)
async def get_products(page: int = 1, page_size: int = 10):
    """Get paginated product list with caching"""
    # Check cache first
    cache_key = f"products:page:{page}:size:{page_size}"
    
    if cache_manager:
        cached_result = await cache_manager.get(cache_key)
        if cached_result:
            return cached_result
    
    # Generate response
    start = (page - 1) * page_size
    end = start + page_size
    
    result = {
        "products": products_db[start:end],
        "total": len(products_db),
        "page": page,
        "page_size": page_size
    }
    
    # Cache the result for 5 minutes
    if cache_manager:
        await cache_manager.set(cache_key, result, ttl=300)
    
    return result


@app.get("/api/products/{product_id}", response_model=Product)
async def get_product(product_id: int):
    """Get a specific product"""
    product = next((p for p in products_db if p["id"] == product_id), None)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found"
        )
    return product


@app.get("/api/products/drift-test", response_model=Product)
async def product_with_drift():
    """
    INTENTIONALLY BROKEN ENDPOINT
    Demonstrates schema drift - missing required 'price' field
    """
    # Missing 'price' field (required)
    # Has 'discount' field (not in schema)
    return {
        "id": 999,
        "name": "Mystery Product",
        "description": "Something",
        # Missing: price (REQUIRED!)
        "stock": 10,
        "category": "Unknown",
        "is_available": True,
        "discount": 0.15  # Extra field not in schema
    }


@app.get("/api/guard/stats")
async def get_guard_stats():
    """
    Get statistics about validation failures, cache, and database
    This endpoint doesn't have a response_model (won't be validated)
    """
    # Access the middleware to get stats
    middleware = None
    for m in app.user_middleware:
        if isinstance(m, dict) and "cls" in m:
            if m["cls"].__name__ == "DetailedResponseValidationMiddleware":
                middleware = m.get("instance")
                break
    
    stats = {
        "validation": middleware.get_failure_report() if middleware and hasattr(middleware, "get_failure_report") else {"message": "Not available"},
        "cache": cache_manager.get_stats() if cache_manager else {"status": "not_initialized"},
        "database": db_pool.get_stats() if db_pool else {"status": "not_initialized"},
        "performance": perf_monitor.get_full_report() if perf_monitor else {"status": "not_initialized"},
        "timestamp": datetime.utcnow().isoformat()
    }
    
    return stats


@app.get("/api/performance/metrics")
async def get_performance_metrics():
    """Get detailed performance metrics"""
    if not perf_monitor:
        return {"error": "Performance monitoring not initialized"}
    
    return perf_monitor.get_full_report()


@app.get("/api/test/null-values", response_model=Product)
async def product_with_null():
    """
    Test endpoint with null values where they shouldn't be
    """
    return {
        "id": 123,
        "name": None,  # Should be string, not null
        "description": "A product",
        "price": 49.99,
        "stock": 5,
        "category": "Test",
        "is_available": True
    }


# Error handler for validation errors (though our middleware handles this gracefully)
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.index:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
