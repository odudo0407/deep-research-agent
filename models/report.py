from pydantic import BaseModel, Field


class Citation(BaseModel):
    index: int
    title: str
    url: str


class ReportSection(BaseModel):
    heading: str
    content: str


class ResearchStats(BaseModel):
    total_sources: int = 0
    total_facts: int = 0
    iterations: int = 0
    duration_seconds: float = 0.0


class ResearchReport(BaseModel):
    title: str
    sections: list[ReportSection] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    stats: ResearchStats = Field(default_factory=ResearchStats)
