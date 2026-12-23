# Technical overview

## Components

| Folder | Purpose |
|---|---|
| `data/` | Sales CSV, `schema.json` (column meanings), `sample_queries.json` (14 DuckDB queries) |
| `backend/analytics/` | Loads the CSV into DuckDB and runs the sample queries |
| `backend/tools/` | `query_validator.py` checks SQL. `query_executor.py` runs it |
| `backend/agents/` | Google ADK agents. `agent.py` defines them, `prompt.py` holds their instructions, `nl2sql.py` is the bridge to the API |
| `backend/main.py` | FastAPI app: `/health`, `/ask`, `/summary` (port 8000) |
| `frontend/dashboard.py` | Streamlit dashboard with filters, charts, AI summary, and chat (port 8502) |
| `config.py` | Paths and the Gemini model name. Loads `.env` |

## Flows

**Chat (`POST /ask`)**
1. The talk2 agent calls `get_schema` to read the columns.
2. It writes one DuckDB `SELECT` on the table `sales`.
3. It calls `validate_query`, which returns `VALID` or an error. It fixes the SQL on errors.
4. It calls `execute_query`, which returns rows or an error.
5. It answers using only the returned numbers.
6. The API returns the answer text, the SQL that ran, and the rows.

**Summary (`GET /summary`)**
1. The summary agent calls `get_all_insights`, which runs all 14 sample queries.
2. It writes bullet points and a suggestion for each notable observation.

## SQL safety

- Only a single `SELECT` statement is allowed.
- Only the table `sales` and its columns (from `schema.json`) can be used.
- Functions such as `read_*`, `glob`, `getenv`, and `query` are blocked.
- Results are capped at 1000 rows.
- Queries stop after 5 seconds.
- The query runs in an in-memory DuckDB connection with external access turned off.

## Configuration

Create `.env` in the project root:

```
GOOGLE_API_KEY=your-key
GEMINI_MODEL=gemini-2.5-flash
```

`GEMINI_MODEL` is optional. The default is `gemini-2.5-flash`. Never commit `.env`.

## Running

```bash
uv sync
uv run uvicorn backend.main:app --port 8000
uv run streamlit run frontend/dashboard.py --server.port 8502
```

The dashboard calls the API at `http://127.0.0.1:8000`, so start the API first.

To test the agent alone, run `adk web` from the project root and choose `backend.agents`.

## Known limits

- Chat answers can come back as a table, not short sentences.
- The summary uses all orders, not the sidebar filters.
- Each chat question calls Gemini, so answers take a few seconds.
