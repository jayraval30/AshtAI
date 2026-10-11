"""
Pydantic schemas for Evidence and Citations.
Links predictions to exact rule IDs and classical text chunk IDs stored in PostgreSQL.
"""
from pydantic import BaseModel
from typing import List, Optional

class RuleEvidence(BaseModel):
    rule_id: str
    rule_name: str
    tradition: str
    weight: float

class ChunkEvidence(BaseModel):
    chunk_id: str
    source_title: str
    author: str
    text_snippet: str
    relevance_score: float

class PredictionEvidencePayload(BaseModel):
    prediction_id: str
    rules: List[RuleEvidence]
    chunks: List[ChunkEvidence]
