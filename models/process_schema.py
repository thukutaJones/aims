from pydantic import BaseModel
from typing import List, Optional

class ElementResult(BaseModel):
    name: str
    present: bool
    confidence: float
    evidence: List[str]
    rationale: Optional[str] = None

class ProcessResponse(BaseModel):
    detail: str
    filename: str
    elements: List[ElementResult]
