from enum import Enum
from pydantic import BaseModel, Field


class ResearchStatus(str, Enum):
    PENDING = "pending"
    PLANNING = "planning"
    RESEARCHING = "researching"
    GENERATING_REPORT = "generating_report"
    COMPLETED = "completed"
    FAILED = "failed"


class SubQuestion(BaseModel):
    id: str = ""
    question: str
    priority: int = 1
    completed: bool = False
    facts_count: int = 0
    source_count: int = 0


class ResearchPlan(BaseModel):
    original_query: str
    sub_questions: list[SubQuestion] = Field(default_factory=list)
    max_iterations: int = 3
    status: ResearchStatus = ResearchStatus.PENDING
    current_iteration: int = 0
