import pytest
from agents.reflector import ReflectorAgent
from models.research import ResearchPlan, SubQuestion
from models.extraction import ExtractedFact, SourceInfo
from models.reflection import ReflectionResult


class TestReflectorAgent:
    @pytest.fixture
    def sample_plan(self) -> ResearchPlan:
        return ResearchPlan(
            original_query="AI agent frameworks in 2026",
            sub_questions=[
                SubQuestion(id="sq-1", question="What are the main frameworks?",
                            priority=1, completed=True, facts_count=3, source_count=2),
                SubQuestion(id="sq-2", question="How do they compare?",
                            priority=2, completed=True, facts_count=1, source_count=1),
            ],
            max_iterations=3,
        )

    @pytest.fixture
    def sample_facts(self) -> list[ExtractedFact]:
        return [
            ExtractedFact(
                fact="LangGraph is a popular framework for building LLM agent workflows.",
                source=SourceInfo(title="Source 1", url="https://example.com/1"),
                sub_question_id="sq-1", confidence=0.85,
            ),
            ExtractedFact(
                fact="CrewAI focuses on role-based agent collaboration.",
                source=SourceInfo(title="Source 2", url="https://example.com/2"),
                sub_question_id="sq-1", confidence=0.8,
            ),
            ExtractedFact(
                fact="AutoGen provides multi-agent conversation capabilities.",
                source=SourceInfo(title="Source 3", url="https://example.com/3"),
                sub_question_id="sq-1", confidence=0.75,
            ),
        ]

    async def test_execute_should_continue_with_new_questions(self, mock_llm, sample_plan, sample_facts):
        mock_llm.chat.return_value = (
            '{"overall_coverage": 0.5, '
            '"coverage_assessment": "Good start but needs more detail.", '
            '"knowledge_gaps": ["Missing performance benchmarks", "Missing pricing comparison"], '
            '"new_sub_questions": [{"question": "What are the performance benchmarks?", "priority": 1}], '
            '"should_continue": true}'
        )
        agent = ReflectorAgent(mock_llm)
        result = await agent.execute(
            query="AI agent frameworks in 2026",
            plan=sample_plan,
            facts=sample_facts,
            max_iterations=3,
        )

        assert isinstance(result, ReflectionResult)
        assert result.should_continue is True
        assert result.overall_coverage == 0.5
        assert len(result.knowledge_gaps) == 2
        assert len(result.new_sub_questions) == 1
        assert result.new_sub_questions[0]["question"] == "What are the performance benchmarks?"

    async def test_execute_should_stop_when_coverage_high(self, mock_llm, sample_plan, sample_facts):
        mock_llm.chat.return_value = (
            '{"overall_coverage": 0.85, '
            '"coverage_assessment": "Adequate coverage across all dimensions.", '
            '"knowledge_gaps": [], '
            '"new_sub_questions": [], '
            '"should_continue": false}'
        )
        agent = ReflectorAgent(mock_llm)
        result = await agent.execute(
            query="AI agent frameworks in 2026",
            plan=sample_plan,
            facts=sample_facts,
            max_iterations=3,
        )

        assert result.should_continue is False
        assert result.overall_coverage == 0.85
        assert len(result.knowledge_gaps) == 0
        assert len(result.new_sub_questions) == 0

    async def test_execute_fallback_on_bad_json(self, mock_llm, sample_plan, sample_facts):
        mock_llm.chat.return_value = "not valid json {{{"
        agent = ReflectorAgent(mock_llm)
        result = await agent.execute(
            query="test",
            plan=sample_plan,
            facts=sample_facts,
            max_iterations=3,
        )

        assert result.should_continue is False
        assert result.overall_coverage == 0.0

    async def test_execute_strips_code_fences(self, mock_llm, sample_plan, sample_facts):
        mock_llm.chat.return_value = (
            '```json\n'
            '{"overall_coverage": 0.7, '
            '"coverage_assessment": "ok", '
            '"knowledge_gaps": ["gap"], '
            '"new_sub_questions": [], '
            '"should_continue": true}\n'
            '```'
        )
        agent = ReflectorAgent(mock_llm)
        result = await agent.execute(
            query="test",
            plan=sample_plan,
            facts=sample_facts,
            max_iterations=3,
        )

        assert result.should_continue is True
        assert result.overall_coverage == 0.7
        assert result.knowledge_gaps == ["gap"]

    async def test_execute_with_empty_facts(self, mock_llm, sample_plan):
        mock_llm.chat.return_value = (
            '{"overall_coverage": 0.0, '
            '"coverage_assessment": "No facts collected yet.", '
            '"knowledge_gaps": ["Everything"], '
            '"new_sub_questions": [], '
            '"should_continue": true}'
        )
        agent = ReflectorAgent(mock_llm)
        result = await agent.execute(
            query="test",
            plan=sample_plan,
            facts=[],
            max_iterations=3,
        )

        assert result.overall_coverage == 0.0
        assert result.should_continue is True
