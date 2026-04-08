from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    amazon_order_id: str = Field(
        ..., min_length=3, max_length=100, examples=["202-1234567-1234567"]
    )
    customer_name: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = Field(None, max_length=500)


class OrderAssociate(BaseModel):
    real_tracking_code: str = Field(..., min_length=5, max_length=100)


class OrderResponse(BaseModel):
    id: int
    amazon_order_id: str
    custom_tracking_code: str
    real_tracking_code: Optional[str]
    customer_name: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Rastreamento público ─────────────────────────────────────────────


class TrackingItem(BaseModel):
    timestamp: int
    message: str


class StatusStep(BaseModel):
    key: str
    label: str
    reached: bool
    is_current: bool
    timestamp: int


class ProcessedTracking(BaseModel):
    current_status_key: str
    current_status_label: str
    status_steps: list[StatusStep]
    tracking_items: list[TrackingItem]


class TrackingResponse(BaseModel):
    """Resposta pública de rastreio. O código real não é exposto ao cliente."""
    custom_code: str
    has_real_code: bool
    tracking: Optional[ProcessedTracking] = None
    message: Optional[str] = None
