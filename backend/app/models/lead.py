from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, UUID4


class RawPost(BaseModel):
    id: Optional[UUID4] = None
    hn_id: int
    thread_id: int
    author: Optional[str] = None
    text: str
    posted_at: Optional[datetime] = None
    fetched_at: Optional[datetime] = None
    status: str = "pending"
    dedup_hash: Optional[str] = None


class LeadBase(BaseModel):
    hn_id: int
    hn_url: Optional[str] = None
    author: Optional[str] = None
    original_text: str
    stack: list[str] = []
    budget_min: Optional[int] = None
    budget_max: Optional[int] = None
    budget_text: Optional[str] = None
    remote: Optional[bool] = None
    timeline: Optional[str] = None
    contact: Optional[str] = None
    lead_type: Optional[str] = None
    description: Optional[str] = None
    is_opportunity: bool = True
    filter_confidence: Optional[float] = None
    posted_at: Optional[datetime] = None


class LeadCreate(LeadBase):
    raw_post_id: Optional[UUID4] = None
    dedup_hash: Optional[str] = None


class Lead(LeadBase):
    id: UUID4
    extracted_at: datetime
    score: Optional[int] = None
    score_reasoning: Optional[str] = None
    feedback: Optional[str] = None
    contacted: bool = False

    class Config:
        from_attributes = True


class LeadScore(BaseModel):
    lead_id: UUID4
    user_id: UUID4
    score: int
    score_reasoning: Optional[str] = None


class LeadFeedback(BaseModel):
    feedback: str
    contacted: Optional[bool] = None
    notes: Optional[str] = None


class FilterResult(BaseModel):
    is_opportunity: bool
    confidence: float
    reason: str


class ExtractionResult(BaseModel):
    stack: list[str] = []
    budget_min: Optional[int] = None
    budget_max: Optional[int] = None
    budget_text: Optional[str] = None
    remote: Optional[bool] = None
    timeline: Optional[str] = None
    contact: Optional[str] = None
    lead_type: Optional[str] = None
    description: str = ""


class ScoreResult(BaseModel):
    score: int
    reasoning: str
