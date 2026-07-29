import uuid
import asyncio
import logging
from fastapi import APIRouter, HTTPException
from api.schemas import (
    ResearchRequest, ResearchResponse, ResearchDetail,
    ReportResponse, HealthResponse,
)
from models.research import ResearchStatus

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory store (replace with DB in production)
_store: dict[str, dict] = {}


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()


@router.post("/research", response_model=ResearchResponse, status_code=202)
async def start_research(req: ResearchRequest):
    research_id = str(uuid.uuid4())[:8]
    _store[research_id] = {
        "query": req.query,
        "status": ResearchStatus.PLANNING,
        "current_iteration": 0,
        "plan": None,
        "report": None,
        "facts": [],
    }

    # Launch background research
    async def _run():
        from di import build_orchestrator
        try:
            orch = build_orchestrator()
            plan = await orch._planner.execute(
                query=req.query, max_sub_questions=req.max_sub_questions,
            )
            plan.max_iterations = req.max_iterations
            _store[research_id]["plan"] = plan
            _store[research_id]["status"] = ResearchStatus.RESEARCHING

            store = _store[research_id]
            all_facts = []
            seen_urls: set[str] = set()
            total_sources = 0

            for iteration in range(1, req.max_iterations + 1):
                plan.current_iteration = iteration
                store["current_iteration"] = iteration

                pending = [sq for sq in plan.sub_questions if not sq.completed]
                pending.sort(key=lambda sq: sq.priority)
                if not pending:
                    break

                new_facts = 0
                for sq in pending:
                    search_results = await orch._searcher.execute(query=sq.question)
                    new_urls = [r.url for r in search_results if r.url not in seen_urls]
                    if not new_urls:
                        sq.completed = True
                        continue

                    for url in new_urls[:3]:
                        seen_urls.add(url)
                        content = await orch._browser.execute(url=url)
                        if not content.text:
                            continue
                        total_sources += 1

                        facts = await orch._extractor.execute(
                            sub_question_id=sq.id,
                            sub_question=sq.question,
                            page_title=content.title,
                            page_url=content.url,
                            page_text=content.text,
                        )
                        for f in facts:
                            if f.fact not in {ef.fact for ef in all_facts}:
                                all_facts.append(f)
                                new_facts += 1

                    sq.completed = True
                    sq.facts_count = len([f for f in all_facts if f.sub_question_id == sq.id])
                    sq.source_count = sum(1 for f in all_facts
                                          if f.sub_question_id == sq.id and f.source.url)

                # ── Reflection (v3) ──
                if orch._reflector:
                    reflection = await orch._reflector.execute(
                        query=req.query, plan=plan, facts=all_facts,
                        max_iterations=req.max_iterations,
                    )
                    if not reflection.should_continue:
                        break
                    if reflection.new_sub_questions:
                        from models.research import SubQuestion
                        next_id = len(plan.sub_questions) + 1
                        for sq_data in reflection.new_sub_questions:
                            plan.sub_questions.append(SubQuestion(
                                id=f"sq-{next_id}",
                                question=sq_data.get("question", ""),
                                priority=sq_data.get("priority", 99),
                            ))
                            next_id += 1

                if new_facts == 0:
                    break

            store["facts"] = all_facts
            store["total_sources"] = total_sources
            store["status"] = ResearchStatus.GENERATING_REPORT

            sub_questions_summary = "\n".join(
                f"- [{'OK' if sq.completed else '  '}] {sq.question} "
                f"(facts: {sq.facts_count}, sources: {sq.source_count})"
                for sq in plan.sub_questions
            )
            report = await orch._reporter.execute(
                query=req.query,
                facts=all_facts,
                sub_questions_summary=sub_questions_summary,
                total_sources=total_sources,
                iterations=plan.current_iteration,
                duration_seconds=0,
            )
            store["report"] = report
            store["status"] = ResearchStatus.COMPLETED
        except Exception:
            logger.exception("Research failed for id=%s", research_id)
            _store[research_id]["status"] = ResearchStatus.FAILED

    asyncio.create_task(_run())

    return ResearchResponse(
        research_id=research_id,
        status=ResearchStatus.PLANNING,
        query=req.query,
    )


@router.get("/research/{research_id}", response_model=ResearchDetail)
async def get_research(research_id: str):
    store = _store.get(research_id)
    if not store:
        raise HTTPException(status_code=404, detail="Research not found")

    plan = store.get("plan")
    sub_questions = []
    facts_count = 0
    sources_count = 0
    if plan:
        sub_questions = [
            {"id": sq.id, "question": sq.question, "priority": sq.priority,
             "completed": sq.completed, "facts_count": sq.facts_count}
            for sq in plan.sub_questions
        ]
    if store.get("facts"):
        facts = store["facts"]
        facts_count = len(facts)
        sources_count = len(set(f.source.url for f in facts))

    return ResearchDetail(
        research_id=research_id,
        status=store["status"],
        query=store["query"],
        current_iteration=store.get("current_iteration", 0),
        sub_questions=sub_questions,
        facts_count=facts_count,
        sources_count=sources_count,
    )


@router.get("/research/{research_id}/report", response_model=ReportResponse)
async def get_report(research_id: str):
    store = _store.get(research_id)
    if not store:
        raise HTTPException(status_code=404, detail="Research not found")
    if store["status"] != ResearchStatus.COMPLETED:
        raise HTTPException(status_code=400, detail=f"Research not completed (status: {store['status'].value})")

    report = store["report"]
    return ReportResponse(
        research_id=research_id,
        title=report.title,
        sections=[s.model_dump() for s in report.sections],
        citations=[c.model_dump() for c in report.citations],
        stats=report.stats.model_dump(),
    )


@router.get("/research/{research_id}/stream")
async def stream_research(research_id: str):
    from fastapi.responses import StreamingResponse
    import json

    async def _event_stream():
        while True:
            store = _store.get(research_id)
            if not store:
                yield f"data: {json.dumps({'error': 'not found'})}\n\n"
                return
            yield f"data: {json.dumps({'status': store['status'].value, 'iteration': store.get('current_iteration', 0)})}\n\n"
            if store["status"] in (ResearchStatus.COMPLETED, ResearchStatus.FAILED):
                return
            await asyncio.sleep(1)

    return StreamingResponse(_event_stream(), media_type="text/event-stream")


@router.delete("/research/{research_id}")
async def cancel_research(research_id: str):
    store = _store.get(research_id)
    if not store:
        raise HTTPException(status_code=404, detail="Research not found")
    if store["status"] in (ResearchStatus.COMPLETED, ResearchStatus.FAILED):
        raise HTTPException(status_code=400, detail="Research already finished")
    store["status"] = ResearchStatus.FAILED
    return {"message": "cancelled", "research_id": research_id}
