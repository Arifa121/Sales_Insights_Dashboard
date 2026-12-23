import asyncio
import uuid
from dataclasses import dataclass

from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner

from backend.analytics.summary import get_all_insights, get_schema
from backend.tools import query_executor, query_validator
from config import GEMINI_MODEL
from .prompt import SUMMARY_INSTRUCTION, TALK2DATA_INSTRUCTION


@dataclass
class TalkAnswer:
    text: str
    sql: str | None
    rows: list[dict]


def validate_query(sql: str) -> str | dict:
    """Check a DuckDB SELECT on the sales table. Returns VALID, or an error to fix the SQL."""
    try:
        return query_validator.validate_query(sql)
    except Exception as err:
        return {"error": str(err)}


def execute_query(sql: str) -> dict:
    """Run a validated DuckDB SELECT on the sales table. Returns the rows, or an error to fix the SQL."""
    try:
        rows = query_executor.execute_query(sql)
    except Exception as err:
        return {"error": str(err)}
    return {"row_count": len(rows), "rows": rows}



summary_agent = Agent(
    name="sales_summary_agent",
    model=GEMINI_MODEL,
    instruction=SUMMARY_INSTRUCTION,
    tools=[get_all_insights],
)

talk2_agent = Agent(
    name="talk2_agent",
    model=GEMINI_MODEL,
    instruction=TALK2DATA_INSTRUCTION,
    tools=[get_schema, validate_query, execute_query],
)

def _run(agent: Agent, message: str) -> list:
    runner = InMemoryRunner(agent=agent, app_name="sales_insights")
    return asyncio.run(runner.run_debug(message, session_id=str(uuid.uuid4()), quiet=True))


def _final_text(events: list) -> str:
    for event in reversed(events):
        if event.is_final_response() and event.content and event.content.parts:
            return "".join(part.text or "" for part in event.content.parts)
    raise RuntimeError("The agent returned no text.")


def _last_query_result(events: list) -> tuple[str | None, list[dict]]:
    """Return the SQL and rows of the last successful execute_query call."""
    pending: dict[str, str] = {}
    result: tuple[str | None, list[dict]] = (None, [])
    for event in events:
        for call in event.get_function_calls():
            if call.name == "execute_query":
                pending[call.id] = call.args.get("sql")
        for response in event.get_function_responses():
            sql = pending.get(response.id)
            if response.name == "execute_query" and sql and "rows" in response.response:
                result = (sql, response.response["rows"])
    return result


def generate_narrative() -> str:
    return _final_text(_run(summary_agent, "Write the sales summary."))


def answer_question(question: str) -> TalkAnswer:
    events = _run(talk2_agent, question)
    sql, rows = _last_query_result(events)
    return TalkAnswer(text=_final_text(events), sql=sql, rows=rows)

root_agent = talk2_agent