
import json
import sqlglot
from sqlglot import exp

from config import BASE_DIR

# Configuration
SCHEMA_PATH = BASE_DIR / "data" / "schema.json"
TABLE_NAME = "sales"
MAX_ROWS = 1000

BLOCKED_FUNCTIONS = {"glob", "getenv", "query", "query_table"}


class SQLValidationError(ValueError):
    pass


def get_allowed_columns():
    """Load valid column names from schema.json."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return {field["name"].lower() for field in schema["fields"]}


ALLOWED_COLUMNS = get_allowed_columns()


def build_safe_query(sql: str) -> str:
    """Validate SQL and return the safe, row-limited query."""

    # 1. Parse SQL
    try:
        statements = sqlglot.parse(sql, read="duckdb")
    except sqlglot.errors.ParseError:
        raise SQLValidationError("Invalid SQL syntax.")

    if len(statements) != 1 or statements[0] is None:
        raise SQLValidationError("Only one SQL statement is allowed.")

    query = statements[0]

    # 2. Allow only SELECT queries
    if not isinstance(query, exp.Query):
        raise SQLValidationError("Only SELECT queries are allowed.")

    # 3. Check table names
    allowed_tables = {TABLE_NAME}

    for cte in query.find_all(exp.CTE):
        allowed_tables.add(cte.alias_or_name.lower())

    for table in query.find_all(exp.Table):
        if table.name.lower() not in allowed_tables:
            raise SQLValidationError(f"Table not allowed: {table.name}")

    # 4. Check column names (select aliases are allowed in ORDER BY and HAVING)
    aliases = {alias.alias.lower() for alias in query.find_all(exp.Alias) if alias.alias}
    for column in query.find_all(exp.Column):
        if column.name.lower() not in ALLOWED_COLUMNS | aliases:
            raise SQLValidationError(f"Unknown column: {column.name}")

    # 5. Block restricted functions (sqlglot keeps unknown functions as Anonymous, which sql_name() doesn't name)
    for func in query.find_all(exp.Func):
        name = (func.name if isinstance(func, exp.Anonymous) else func.sql_name()).lower()

        if name in BLOCKED_FUNCTIONS or name.startswith("read_"):
            raise SQLValidationError(f"Function not allowed: {name}")

    # 6. Limit returned rows
    limit = query.args.get("limit")

    if limit is None:
        query = query.limit(MAX_ROWS)
    else:
        try:
            requested_limit = int(limit.expression.name)
        except (AttributeError, TypeError, ValueError):
            raise SQLValidationError("Only numeric LIMIT values are allowed.")

        if requested_limit > MAX_ROWS:
            query = query.limit(MAX_ROWS)

    return query.sql(dialect="duckdb")


def validate_query(sql: str) -> str:
    """Check the SQL and return VALID if it can be executed."""
    build_safe_query(sql)
    return "VALID"
