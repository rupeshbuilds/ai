from pydantic import BaseModel
from typing import List, Optional

class Citation(BaseModel):
    chunk_id: str
    page_start: int
    page_end: int
    quote: str

class RiskFlag(BaseModel):
    title: str
    severity: str  # LOW/MED/HIGH
    rationale: str
    citations: List[Citation]

class MissingItem(BaseModel):
    item: str
    why_needed: str

class KycAnalysis(BaseModel):
    client_summary: str
    risk_flags: List[RiskFlag]
    missing_items: List[MissingItem]
    notes: Optional[str] = None

