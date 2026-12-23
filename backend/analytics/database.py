import duckdb
import pandas as pd

from config import DATA_PATH


def get_connection():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Sales CSV not found: {DATA_PATH}")

    conn = duckdb.connect(database=":memory:")
    sales = conn.read_csv(str(DATA_PATH), header=True)
    conn.register("sales", sales)
    return conn


def run_query(sql: str) -> pd.DataFrame:
    conn = get_connection()
    try:
        return conn.execute(sql).df()
    finally:
        conn.close()