from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class AskResponse(BaseModel):
    question: str
    sql: str | None
    rows: list[dict]
    explanation: str
    latency_ms: float

class SummaryResponse(BaseModel):
    summary: str
    latency_ms: float