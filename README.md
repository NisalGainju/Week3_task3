# Task 3 - Text-to-SQL Prompt Chain Pipeline

This folder contains a complete Text-to-SQL execution pipeline built with Streamlit and a PostgreSQL database. The app accepts natural language questions, decomposes them into SQL, validates and executes the SQL against the `classicmodels` schema, and displays results in a web UI.

## Files

- `docker-compose.yml` - Defines a PostgreSQL service and a Streamlit app service.
- `Dockerfile` - Builds the Streamlit application container.
- `streamlit_app.py` - Streamlit frontend and orchestration for the Text-to-SQL pipeline.
- `executor.py` - Pipeline execution logic for prompt chaining, SQL generation, validation, and query execution.
- `database.py` - Database connection utilities.
- `evaluate.py` - Evaluation utilities for prompt chain results.
- `sql_generator.py` - SQL generation helper functions.
- `validator.py` - SQL validation and security checks.
- `seed.sql` - Database seed script for initializing the `classicmodels` schema.
- `logs/query_logs.json` - Execution logs for audit and retry tracking.
- `requirements.txt` - Python dependencies.

## Setup

1. Create a `.env` file in this folder with your environment variables:
   - `GEMINI_API_KEY`
   - `DB_PASSWORD`
   - `DB_USER` (optional)
   - `DB_HOST` (optional)
   - `DB_PORT` (optional)
   - `DB_NAME` (optional, default: `classicmodels`)

2. Build and run the app with Docker Compose from the `task3` folder:

```bash
docker compose up --build
```

3. Open the Streamlit app in your browser:

```
http://localhost:8501
```

## Usage

- Ask natural language questions about the ClassicModels dataset.
- The app will show generated case-sensitive SQL, execution status, and result tables.
- The sidebar includes an audit trail of recent query executions.

## Notes

- The pipeline uses strict prompt chaining and schema-aware SQL generation.
- `logs/query_logs.json` stores execution metadata, retries, and status history.
- The app is designed to run inside Docker, but you can also install dependencies locally with `pip install -r requirements.txt` and run `python streamlit_app.py`.

## Recommended workflow

1. Start PostgreSQL and Streamlit with `docker compose up --build`.
2. Open the web UI at `http://localhost:8501`.
3. Submit questions and inspect generated SQL and query results.
4. Use the sidebar to refresh and review the most recent execution logs.
