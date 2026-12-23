import json

import pandas as pd
import math
from google.adk.tools import ToolContext

from backend.analytics.database import run_query
from typing import Any

from config import BASE_DIR

SCHEMA_PATH = BASE_DIR / "data" / "schema.json"
QUERIES_PATH = BASE_DIR / "data" / "sample_queries.json"


def _load_queries() -> dict[str, str]:
    spec = json.loads(QUERIES_PATH.read_text(encoding="utf-8"))
    return {query["id"]: query["sql"] for query in spec["queries"]}


QUERIES = _load_queries()

def get_schema(tool_context: ToolContext) -> list[dict]:
    """Return the sales table columns, each with its name, type and description."""
    spec = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    columns = [
        {"name": field["name"], "type": field["type"], "description": field["description"]}
        for field in spec["fields"]
    ]
    tool_context.state["schema"] = columns
    return columns

def clean_data(data):
    if isinstance(data, dict):
        return {
            key: clean_data(value)
            for key, value in data.items()
        }

    if isinstance(data, list):
        return [clean_data(value) for value in data]

    if pd.isna(data):
        return None

    if isinstance(data, float) and not math.isfinite(data):
        return None

    return data

def run_sample_query(query_id: str) -> pd.DataFrame:
    """Run a sample query by ID and return it as a DataFrame, for the dashboard."""
    return run_query(QUERIES[query_id])

def get_all_insights(tool_context: ToolContext) -> dict:
    """Run every sample query and return all results keyed by query ID."""
    results = {
        query_id: clean_data(
            run_sample_query(query_id).to_dict("records")
        )
        for query_id in QUERIES
    }

    tool_context.state["results"] = results
    return results

def get_result(query_id: str, tool_context: ToolContext) -> dict:
    """Run the sample query with the given ID and return its rows. Valid IDs are listed in the instructions."""
    rows = run_sample_query(query_id).to_dict("records")
    tool_context.state.setdefault("results", {})[query_id] = rows
    return {"query_id": query_id, "rows": rows}


def load_orders() -> pd.DataFrame:
    """Load all orders from the sales table, ordered by date and ID, and return as a DataFrame."""
    orders = run_query("SELECT * FROM sales ORDER BY order_date, order_id")
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    return orders