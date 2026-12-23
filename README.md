# Sales Insights Dashboard

A Streamlit dashboard for 30 sales orders (July to December 2026), with a FastAPI backend and Google ADK agents for summaries and questions.

## Screenshots

Architecture:

![Architecture diagram](image/README/1798005877938.png)

Google ADK dev UI, showing `talk2_agent` calling `get_schema`, `validate_query`, and `execute_query`:

![ADK dev UI trace](image/README/1798006332902.png)

Dashboard with the AI summary and the chat panel:

![Dashboard chat](image/README/1798008559804.png)

Dashboard with the AI summary and KPIs:

![Dashboard KPIs](image/README/1798008578494.png)

## Last updates

- 2026-12-23: API key protection on every endpoint (`X-API-Key` header), with a clear message for questions under 3 characters
- 2026-12-23: Dashboard buttons split into summary generation and data chat
- 2026-12-23: Architecture diagram and ADK screenshot added to the docs
- 2026-12-23: Streamlit frontend and FastAPI backend with ADK agents added
- 2026-12-23: Initial commit

## Stack

- DuckDB runs all queries on `data/sales_data.csv`
- Streamlit dashboard in `frontend/dashboard.py`
- FastAPI backend in `backend/main.py`
- Google ADK agents with Gemini in `backend/agents/`

## Setup

```bash
uv sync
```

Create a `.env` file in the project root:

```
GOOGLE_API_KEY=your_key_here
API_KEY=choose_a_long_random_value
```

`API_KEY` protects the API. Every request must send it in the `X-API-Key` header.

## Run

Start the API:

```bash
uv run uvicorn backend.main:app --port 8000
```

Start the dashboard in a second terminal:

```bash
uv run streamlit run frontend/dashboard.py --server.port 8502
```

Open http://localhost:8502.

To test the ADK agents alone in the web, run this from the project root:

```bash
uv run adk web
```

Then choose `backend.agents` in the browser page.

## Endpoints

- `GET /health`: check that the API is running
- `POST /ask`: ask a question about the sales data
- `GET /summary`: generate a written sales summary

## Data

- `data/sales_data.csv`: the orders
- `data/schema.json`: column names, types, and descriptions
- `data/sample_queries.json`: 14 verified DuckDB queries
