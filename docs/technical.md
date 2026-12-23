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
API_KEY=choose-a-long-random-string
```

`GEMINI_MODEL` is optional. The default is `gemini-2.5-flash`. Never commit `.env`.

`API_KEY` protects the API. Every request must send it in the `X-API-Key` header. If `API_KEY` is not set on the server, the API returns 503 and refuses all requests. The dashboard reads the same value from its own `API_KEY` setting and sends it with each call.

## Running

```bash
uv sync
uv run uvicorn backend.main:app --port 8000
uv run streamlit run frontend/dashboard.py --server.port 8502
```

The dashboard calls the API at `http://127.0.0.1:8000` by default, so start the API first. To point it elsewhere, set the `API_URL` environment variable.

To test the ADK agents alone in the web, run this from the project root:

```bash
adk web
```

Then choose `backend.agents` in the browser page.

## Deployment

Both parts live in this one repository. Each host deploys a different folder from it.

```mermaid
flowchart LR
    repo["GitHub repository"]
    st["Render<br/>frontend/"]
    rd["Render<br/>backend/"]
    gm["Gemini API"]
    repo -->|"deploys"| st
    repo -->|"deploys"| rd
    st -->|"HTTPS"| rd
    rd -->|"HTTPS"| gm
```

`requirements.txt` lists every package both parts need. Streamlit Community Cloud and Render install from it. If you change dependencies in `pyproject.toml`, regenerate it with `uv export --no-hashes --no-emit-project --no-header > requirements.txt`.

**1. Deploy the backend on Render first.** This gives you the API URL.

1. In Render, choose **New > Web Service** and select this GitHub repository.
2. Set these values:
   - Runtime: Python
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: leave blank. `/health` now needs an API key, and Render's health check can't send one.
3. Under **Environment**, add:
   - `GOOGLE_API_KEY` = your Gemini key (keep it secret)
   - `API_KEY` = a long random string you choose (keep it secret)
   - `PYTHON_VERSION` = `3.12`
4. Click **Create Web Service**. When it is live, copy its URL, for example `https://sales-api.onrender.com`.
5. Test it with a key: `curl -H "X-API-Key: <your API_KEY>" https://sales-api.onrender.com/health`. Without a key you'll get 401, which is expected.

**2. Deploy the frontend on Streamlit Community Cloud.**

1. Go to share.streamlit.io and click **Create app**.
2. Choose this repository and the `main` branch.
3. Set **Main file path** to `frontend/dashboard.py`.
4. Under **Advanced settings**, choose Python 3.12.
5. Under **Secrets**, add the API URL from step 1:
   ```toml
   API_URL = "https://sales-api.onrender.com"
   API_KEY = "the-same-key-as-the-API"
   ```
   Streamlit exposes root-level secrets as environment variables, so the dashboard reads this value as `API_URL`.
6. Click **Deploy**.

**Notes**

- Free services sleep when idle. The first load after a pause can take a minute.
- The dashboard reads the CSV directly, so `data/` must stay in the repository.
- Never commit `.env` or put the Gemini key in code. Keep it in Render's environment settings.

## Known limits

- Chat answers can come back as a table, not short sentences.
- The summary uses all orders, not the sidebar filters.
- Each chat question calls Gemini, so answers take a few seconds.
