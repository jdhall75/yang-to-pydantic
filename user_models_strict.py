"""Auto-generated Pydantic models from YANG modules."""

from typing import Optional, List, Union, Any, Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator
from enum import Enum


# Module: simple-user
# Prefix: user
# Simple user management module

class UserRole(str, Enum):
    # Administrator with full access
    ADMIN = "admin"
    # Regular user
    USER = "user"
    # Guest with limited access
    GUEST = "guest"


class User(BaseModel):
    """Individual user entry"""
    model_config = ConfigDict(strict=True, populate_by_name=True)

    username: Optional[str] = Field(description="Unique username", default=None)
    email: str = Field(description="User email address")
    role: Optional[UserRole] = Field(description="User role", default="user")
    active: Optional[bool] = Field(description="Whether the user account is active", default=True)
    age: Optional[int] = Field(description="User age", default=None)


class Users(BaseModel):
    """User management container"""
    model_config = ConfigDict(strict=True, populate_by_name=True)

    user: List[User] = Field(description="Individual user entry", default_factory=list)


