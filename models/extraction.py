from pydantic import BaseModel, Field


class SourceInfo(BaseModel):
    """来源信息，v4 增加 credibility_score 和 conflicting_with 字段。"""
    title: str = ""
    url: str = ""
    domain: str = ""
    credibility_score: float = Field(default=0.5, ge=0.0, le=1.0)


class BrowserContent(BaseModel):
    url: str
    title: str = ""
    text: str = ""
    fetched_at: str = ""


class ExtractedFact(BaseModel):
    fact: str
    source: SourceInfo = Field(default_factory=SourceInfo)
    sub_question_id: str = ""
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    conflicting_with: list[str] = Field(default_factory=list)
