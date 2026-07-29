import pytest
from agents.planner import PlannerAgent
from models.research import ResearchPlan, SubQuestion


class TestPlannerAgent:
    async def test_execute_returns_plan(self, mock_llm):
        mock_llm.chat.return_value = '{"sub_questions": [{"question": "Q1", "priority": 1}, {"question": "Q2", "priority": 2}]}'
        agent = PlannerAgent(mock_llm)
        plan = await agent.execute(query="test query")

        assert isinstance(plan, ResearchPlan)
        assert plan.original_query == "test query"
        assert len(plan.sub_questions) == 2
        assert plan.sub_questions[0].id == "sq-1"

    async def test_execute_fallback_on_bad_json(self, mock_llm):
        mock_llm.chat.return_value = "not valid json at all"
        agent = PlannerAgent(mock_llm)
        plan = await agent.execute(query="test query")

        assert len(plan.sub_questions) == 1
        assert plan.sub_questions[0].question == "test query"

    async def test_execute_strips_code_fences(self, mock_llm):
        mock_llm.chat.return_value = '```json\n{"sub_questions": [{"question": "Q1", "priority": 1}]}\n```'
        agent = PlannerAgent(mock_llm)
        plan = await agent.execute(query="test query")

        assert len(plan.sub_questions) == 1
        assert plan.sub_questions[0].question == "Q1"
