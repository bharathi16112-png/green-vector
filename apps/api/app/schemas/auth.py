"""
Auth schemas — Module 07

TokenResponse: returned by POST /api/v1/auth/login
UserProfile:   returned by GET  /api/v1/auth/me
LoginRequest:  request body for POST /api/v1/auth/login
"""

from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserProfile(BaseModel):
    sub: str
    role: str
    username: str
