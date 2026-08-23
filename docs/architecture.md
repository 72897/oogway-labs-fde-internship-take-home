# Architecture

## Database Schema

- `chat_sessions`: `id`, `user_id`, `title`, `provider`, timestamps.
- `messages`: `session_id`, `role`, `content`, metadata JSON for citations/artifacts, timestamp.
- `source_documents`: transcript metadata, source path, title, guest, URL, publication date.
- `source_chunks`: document FK, chunk index, content, token count, normalized terms.

## API Boundaries

FastAPI owns persistence, retrieval, model routing, structured errors, and artifact preparation. React owns chat state, display, Markdown rendering, and final client-side artifact isolation.

## Ingestion And Retrieval Flow

1. `python -m app.ingest` clones `LennysNewsletter/lennys-newsletterpodcastdata`.
2. Markdown files in `podcasts/` are parsed for frontmatter and body text.
3. Transcripts are chunked with overlap and stored in Postgres.
4. Query terms are scored against stored chunk terms with IDF-like weighting.
5. Top chunks are inserted into the agent context and returned as citations.

## Agent Routing

The agent layer exposes four modes:

- `answer`: grounded conversational answer.
- `ship30`: dedicated writing skill with explicit Ship 30 style principles.
- `artifact_markdown`: Markdown artifact generation.
- `artifact_html`: HTML/CSS artifact generation with safety constraints.

The same request/response contract supports all modes, which keeps the UI simple and the backend extensible.

## Model Toggle

`LLM_PROVIDER` chooses `ollama`, `openai`, or `anthropic`. Provider-specific model names and keys live in `.env`. Missing cloud keys return graceful operational errors instead of crashing the app. Ollama is the default required local demo path.

## Security

Generated HTML is untrusted. The backend removes scripts, event handlers, dangerous URL schemes, and interactive embed/form tags. The frontend sanitizes again with DOMPurify and renders HTML through an iframe with an empty `sandbox` attribute, blocking script execution, form submission, top navigation, and same-origin access.

## Observability

The backend emits structured JSON logs for startup and database failures. Health checks expose database state, provider, model, indexed chunks, and configuration warnings. Model failures are returned as graceful assistant messages with citations preserved when retrieval succeeded.

## Deployment Topology

Local Compose topology:

- Browser -> Vite frontend on `5173`
- Frontend -> FastAPI on `8000`
- FastAPI -> Postgres on `5432`
- FastAPI -> Ollama on `11434`

Cloud topology can keep the same API/frontend split and replace local Postgres with Supabase/Railway Postgres. Cloud LLM providers require only `.env` changes.
