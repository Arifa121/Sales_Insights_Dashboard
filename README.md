# Sales Insights Dashboard

A Streamlit dashboard for 30 sales orders (July to December 2026), with a FastAPI backend and Google ADK agents for summaries and questions.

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
```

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

## Endpoints

- `GET /health`: check that the API is running
- `POST /ask`: ask a question about the sales data
- `GET /summary`: generate a written sales summary

## Data

- `data/sales_data.csv`: the orders
- `data/schema.json`: column names, types, and descriptions
- `data/sample_queries.json`: 14 verified DuckDB queries
