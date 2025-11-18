"""
Database Schemas for the Streetwear Store

Each Pydantic model represents a collection in MongoDB.
Collection name is the lowercase of the class name.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, EmailStr


class User(BaseModel):
    name: str = Field(..., description="Full name")
    email: EmailStr = Field(..., description="Email address")
    address: Optional[str] = Field(None, description="Address")
    age: Optional[int] = Field(None, ge=0, le=120, description="Age in years")
    is_active: bool = Field(True, description="Whether user is active")


class Product(BaseModel):
    title: str = Field(..., description="Product title")
    description: Optional[str] = Field(None, description="Product description")
    price: float = Field(..., ge=0, description="Price in dollars")
    category: str = Field(..., description="Product category")
    in_stock: bool = Field(True, description="Whether product is in stock")

    # Extended fields for storefront experience
    images: List[str] = Field(default_factory=list, description="Image URLs")
    sizes: List[str] = Field(default_factory=list, description="Available sizes")
    colors: List[str] = Field(default_factory=list, description="Color options")
    tags: List[str] = Field(default_factory=list, description="Product tags")
    featured: bool = Field(False, description="Showcase on hero/featured")
    new_arrival: bool = Field(False, description="Mark as new arrival")
