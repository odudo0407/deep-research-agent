from pydantic import BaseModel, Field


class ReflectionResult(BaseModel):
    """反思评估结果：评估覆盖率、识别知识空白、决定是否继续研究。"""
    overall_coverage: float = Field(default=0.0, ge=0.0, le=1.0)
    coverage_assessment: str = ""
    knowledge_gaps: list[str] = Field(default_factory=list)
    new_sub_questions: list[dict] = Field(default_factory=list)
    should_continue: bool = False
