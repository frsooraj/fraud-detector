from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class TransactionRequest(BaseModel):
    user_id: str = Field(..., description="Unique identifier for the user", example="usr_12345")
    amount: float = Field(..., description="Transaction amount in USD", example=150.50)
    timestamp: datetime = Field(..., description="UTC timestamp of the transaction")
    lat: float = Field(..., description="Latitude of the transaction device", example=40.7128)
    lon: float = Field(..., description="Longitude of the transaction device", example=-74.0060)
    device_id: str = Field(..., description="Unique identifier for the device", example="dev_9876")

class VerificationResponse(BaseModel):
    transaction_id: Optional[str] = Field(None, description="A unique tracking ID for this transaction check")
    risk_score: float = Field(..., description="Calculated risk score from 0.0 (safe) to 1.0 (high risk)", example=0.15)
    action: str = Field(..., description="Determine action: APPROVE, FLAG, or BLOCK", example="APPROVE")
    reasons: list[str] = Field([], description="List of triggered rules or reasons if flagged/blocked")
