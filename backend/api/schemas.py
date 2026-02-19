"""API request/response schemas using Pydantic."""
from pydantic import BaseModel, Field, validator
from typing import Optional, List


class IncidentCreateSchema(BaseModel):
    """Schema for creating an incident."""
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    priority: str = Field(default='medium')

    @validator('priority')
    def validate_priority(cls, v):
        allowed = {'low', 'medium', 'high', 'critical'}
        if v not in allowed:
            raise ValueError(f"Priority must be one of {allowed}")
        return v


class IncidentAssignSchema(BaseModel):
    """Schema for assigning an engineer."""
    engineer: str = Field(..., min_length=1, max_length=255)


class IncidentResponseSchema(BaseModel):
    """Schema for incident response."""
    incident_id: str
    title: str
    description: str
    status: str
    priority: str
    created_at: str
    updated_at: str
    assigned_engineer: Optional[str]
    valid_transitions: List[str]
    event_count: int
    
    class Config:
        from_attributes = True


class IncidentEventResponseSchema(BaseModel):
    """Schema for incident event response."""
    event_id: str
    incident_id: str
    event_type: str
    timestamp: str
    old_status: Optional[str]
    new_status: Optional[str]
    assigned_engineer: Optional[str]
    metadata: dict


class ErrorResponseSchema(BaseModel):
    """Schema for error responses."""
    error: str
    message: str
    request_id: Optional[str] = None


class PriorityChangeSchema(BaseModel):
    """Schema for changing incident priority."""
    priority: str = Field(..., min_length=1)

    @validator('priority')
    def validate_priority(cls, v):
        allowed = {'low', 'medium', 'high', 'critical'}
        if v not in allowed:
            raise ValueError(f"Priority must be one of {allowed}")
        return v


class CommentCreateSchema(BaseModel):
    """Schema for creating a comment."""
    content: str = Field(..., min_length=1, max_length=5000)


class CommentResponseSchema(BaseModel):
    """Schema for comment response."""
    comment_id: str
    incident_id: str
    author_id: str
    author_name: str
    content: str
    created_at: str


# ---- Auth Schemas ----

class RegisterSchema(BaseModel):
    """Schema for user registration."""
    username: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=255)
    role: str = Field(default='viewer')
    display_name: Optional[str] = None

    @validator('role')
    def validate_role(cls, v):
        allowed = {'admin', 'engineer', 'viewer'}
        if v not in allowed:
            raise ValueError(f"Role must be one of {allowed}")
        return v


class LoginSchema(BaseModel):
    """Schema for user login."""
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class UserResponseSchema(BaseModel):
    """Schema for user response."""
    user_id: str
    username: str
    role: str
    display_name: Optional[str]
    created_at: str
    updated_at: str


class AuthResponseSchema(BaseModel):
    """Schema for auth response (user + token)."""
    user: UserResponseSchema
    token: str

