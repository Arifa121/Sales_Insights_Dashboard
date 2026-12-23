import json
import threading

import duckdb

from backend.tools.query_validator import build_safe_query
from config import DATA_PATH

QUERY_TIMEOUT_SECONDS = 5


def _connect() -> duckdb.DuckDBPyConnection:
    conn = duckdb.connect(database=":memory:")
    csv_path = str(DATA_PATH).replace("'", "''")
    conn.execute(f"CREATE TABLE sales AS SELECT * FROM read_csv('{csv_path}', header = true)")
    conn.execute("SET enable_external_access = false")
    return conn


def execute_query(sql: str, timeout_seconds: float = QUERY_TIMEOUT_SECONDS) -> list[dict]:
    """Validate the SQL, then run it against the sales table with a time limit. Returns JSON-safe rows."""
    safe_sql = build_safe_query(sql)
    conn = _connect()
    timer = threading.Timer(timeout_seconds, conn.interrupt)
    timer.start()
    try:
        df = conn.execute(safe_sql).df()
    except duckdb.InterruptException as err:
        raise TimeoutError(f"Query took longer than {timeout_seconds} seconds.") from err
    finally:
        timer.cancel()
        conn.close()
    return json.loads(df.to_json(orient="records", date_format="iso"))
