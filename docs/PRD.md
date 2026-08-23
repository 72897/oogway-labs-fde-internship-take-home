# PRD

## Discovery Brief

Primary user: product managers, growth leads, and founder-office operators who already trust Lenny's Podcast as a source of product judgment but do not have time to search transcripts manually.

Problem: they need grounded answers, reusable memos, and polished written artifacts for strategy work. The assistant removes transcript searching, prompt crafting, and copy formatting.

Success metric: in evaluation, a user can get a cited answer and a rendered artifact in under 3 minutes after the app is running. Operationally, at least 80% of supported product/growth questions should return one or more relevant citations from the ingested corpus.

Assumptions:

- The public Lenny starter repository is acceptable for the take-home demo.
- Local demo quality is judged more on grounding and operability than frontier-model prose.
- A small internal team is the target, not public internet traffic.
- Postgres is required for persistence, but retrieval can be implemented without pgvector for a simpler local setup.

Scope included:

- FastAPI backend, React frontend, Postgres persistence, Docker Compose.
- Ollama local model and optional OpenAI/Anthropic providers.
- Transcript ingestion, chunking, source traceability, cited answers.
- Dedicated Ship 30 content mode.
- Markdown and HTML artifact generation with in-app rendering.
- Automated tests and manual UI test plan.

Scope excluded:

- Authentication and multi-tenant authorization, because the assignment focuses on a local evaluator workflow.
- Streaming responses, because robust sessions and artifacts matter more for the first handoff.
- Embedding service and pgvector, because the local demo should run with minimal external dependencies.

Risks and trade-offs:

- Hallucination: prompts require transcript-only answers and empty retrieval returns an explicit refusal.
- Retrieval quality: keyword scoring is transparent and easy to run, but misses semantic matches.
- Latency: Ollama on a CPU can be slow; cloud providers can be selected in `.env`.
- Data leakage: secrets live outside source control and generated artifacts are treated as untrusted.
- Artifact safety: HTML is server-stripped and client-sanitized, then rendered in a sandboxed iframe.

## User Flows

1. User opens the app, sees provider/model/index status, and starts a new chat.
2. User asks a product or growth question.
3. Backend retrieves transcript chunks, calls the selected model, persists messages, and returns citations.
4. User switches to essay mode to create a Ship 30 style post grounded in the same corpus.
5. User switches to artifact mode and sees rendered Markdown or HTML beside the chat.

## Acceptance Criteria

- A fresh evaluator can run the app with Docker Compose.
- `/health` reports database status, provider, model, and indexed chunks.
- New chats create independent session IDs.
- Conversations and metadata persist in Postgres.
- Answers include citations when retrieval succeeds.
- Unsupported questions acknowledge lack of evidence.
- Artifact viewer renders Markdown and sandboxed HTML in-app.

## Implementation Plan

1. Build persistence models and API contracts.
2. Add transcript ingestion and retrieval.
3. Add agent routing for answer, essay, and artifact modes.
4. Add model configuration adapters.
5. Build the chat UI and artifact viewer.
6. Add docs, tests, and operational handoff.
