"""
Pydantic Models for API Responses
These models define the expected structure of API responses
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    """User role enumeration"""
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


class User(BaseModel):
    """User response model"""
    id: int = Field(..., description="Unique user identifier")
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    role: UserRole = UserRole.USER
    is_active: bool = True
    created_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "username": "johndoe",
                "email": "john@example.com",
                "role": "user",
                "is_active": True,
                "created_at": "2026-01-21T10:30:00"
            }
        }


class UserCreate(BaseModel):
    """User creation request model"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    role: Optional[UserRole] = UserRole.USER


class Product(BaseModel):
    """Product response model"""
    id: int
    name: str
    description: Optional[str] = None
    price: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    category: str
    is_available: bool = True
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 101,
                "name": "Laptop",
                "description": "High-performance laptop",
                "price": 999.99,
                "stock": 15,
                "category": "Electronics",
                "is_available": True
            }
        }


class ProductList(BaseModel):
    """Product list response with pagination"""
    products: List[Product]
    total: int
    page: int
    page_size: int


class HealthCheck(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    version: str
    environment: str


class ErrorDetail(BaseModel):
    """Validation error detail"""
    route: str
    expected_model: str
    validation_errors: List[dict]
    response_sample: dict
    timestamp: datetime
