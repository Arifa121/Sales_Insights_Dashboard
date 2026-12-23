import json

import pandas as pd

from backend.analytics.database import run_query
from config import BASE_DIR

QUERIES_PATH = BASE_DIR / "data" / "sample_queries.json"


def _load_queries() -> dict[str, str]:
    spec = json.loads(QUERIES_PATH.read_text(encoding="utf-8"))
    return {query["id"]: query["sql"] for query in spec["queries"]}


QUERIES = _load_queries()


def get_result(query_id: str) -> pd.DataFrame:
    return run_query(QUERIES[query_id])


def load_orders() -> pd.DataFrame:
    orders = run_query("SELECT * FROM sales ORDER BY order_date, order_id")
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    return orders