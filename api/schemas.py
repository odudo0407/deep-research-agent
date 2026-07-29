from pydantic import BaseModel, Field
from models.research import ResearchStatus


class ResearchRequest(BaseModel):
    query: str
    max_iterations: int = Field(default=3, ge=1, le=10)
    max_sub_questions: int = Field(default=5, ge=1, le=10)


class ResearchResponse(BaseModel):
    research_id: str
    status: ResearchStatus
    query: str
    current_iteration: int = 0


class ResearchDetail(ResearchResponse):
    sub_questions: list[dict] = Field(default_factory=list)
    facts_count: int = 0
    sources_count: int = 0
    elapsed_seconds: float = 0.0


class ReportResponse(BaseModel):
    research_id: str
    title: str
    sections: list[dict] = Field(default_factory=list)
    citations: list[dict] = Field(default_factory=list)
    stats: dict = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str = "ok"
