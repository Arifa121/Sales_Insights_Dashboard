import time

from backend.agents.agent import answer_question as ask_talk2_agent
from backend.agents.agent import generate_narrative
from backend.schemas import AskResponse, SummaryResponse


def answer_question(question: str) -> AskResponse:
    """Answer a question using the NL-to-SQL agent."""
    started = time.perf_counter()
    answer = ask_talk2_agent(question)
    return AskResponse(
        question=question,
        sql=answer.sql,
        rows=answer.rows,
        explanation=answer.text,
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
    )

def summarize() -> SummaryResponse:
    """Generate a summary using the narrative agent."""
    started = time.perf_counter()
    return SummaryResponse(
        summary=generate_narrative(),
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
    )