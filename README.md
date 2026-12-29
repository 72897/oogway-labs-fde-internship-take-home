# The Lenny Growth Assistant

A full-stack, AI-powered internal assistant for product and growth teams. It ingests Lenny's Podcast transcripts, answers grounded questions with citations, generates Ship 30 for 30 style essays, and renders Markdown or isolated HTML artifacts beside the chat.

## The problem it solves

Lenny's Podcast has hundreds of hours of advice for product and growth teams. Nobody has time to listen again to find the one answer they remember.

**What users run into**

- Search finds an episode, not the sentence that matters
- A general chatbot gives advice without saying who said it
- Turning an answer into a post or a page is another hour of work

## Architecture

- `frontend/`: Vite + React chat UI with model status, source citations, mode controls, and a viewer for the pages it makes.
- `backend/`: FastAPI API, SQLAlchemy persistence, agent routing, model adapters, transcript ingestion, retrieval, and tests.
- `postgres`: Stores sessions, messages, transcript documents, and chunks.
- `ollama`: Local LLM provider for the required demo.

The app defaults to Ollama and can switch to OpenAI or Anthropic through `.env` without code changes.

## Prerequisites

- Docker Desktop
- Git
- Optional local testing: Python 3.12+ and Node 22+

## One-command Startup

```bash
cp .env.example .env
docker compose up --build
```

In a second terminal, pull the local model and ingest the public Lenny starter dataset:

```bash
docker compose exec ollama ollama pull llama3.2:3b
docker compose exec api python -m app.ingest --limit 50
```

Open `http://localhost:5173`.

## Environment Variables

- `LLM_PROVIDER`: `ollama`, `openai`, or `anthropic`.
- `OLLAMA_BASE_URL`: defaults to the Compose service URL.
- `OLLAMA_MODEL`: defaults to `llama3.2:3b`.
- `OPENAI_API_KEY`, `OPENAI_MODEL`: required only when `LLM_PROVIDER=openai`.
- `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`: required only when `LLM_PROVIDER=anthropic`.
- `DATABASE_URL`: Postgres connection string.
- `MAX_CONTEXT_CHUNKS`: number of transcript chunks supplied to the agent.

Never commit a filled `.env`.

## API

- `GET /health`: database, provider, model, indexed chunk count, warnings.
- `POST /sessions`: start a new independent chat session.
- `GET /sessions?user_id=demo-user`: list sessions.
- `GET /sessions/{id}/messages`: load session messages.
- `POST /chat`: create a session and send a message.
- `POST /chat/{id}`: continue a session.

Chat modes: `answer`, `ship30`, `artifact_markdown`, `artifact_html`.

## Tests

```bash
cd backend
python -m pip install -r requirements.txt
pytest
```

The automated tests cover ingestion, retrieval, and health contract behavior using an in-memory database.

## Troubleshooting

- No answers: run ingestion and confirm `/health` shows indexed chunks.
- Ollama unavailable: run `docker compose exec ollama ollama pull llama3.2:3b` and check `OLLAMA_BASE_URL`.
- Cloud provider error: confirm the selected provider has its API key set.
- Database error: restart `postgres` or remove the Compose volume during a reset.
- Empty retrieval: ask about product/growth topics covered by the ingested transcripts or ingest more episodes.

## Demo Video Checklist

Record 2-3 minutes with camera on:

1. State the problem: product/growth teams need grounded reusable content from Lenny transcripts.
2. Show `/health` or the UI status proving Ollama is selected.
3. Ask a grounded growth question and point to citations.
4. Generate a Ship 30 essay.
5. Generate an HTML artifact and show the sandboxed viewer.
6. Mention one trade-off: simple keyword retrieval keeps local setup fast, but embeddings/pgvector would improve semantic recall.
