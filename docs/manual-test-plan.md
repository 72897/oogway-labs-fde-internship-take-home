# Manual Test Plan

1. Start Docker Compose and open `http://localhost:5173`.
2. Confirm the status strip shows provider `ollama`, a model name, and a non-zero chunk count after ingestion.
3. Ask: `What should a growth team do before scaling acquisition?`
4. Confirm the answer includes citations and does not invent unsupported claims.
5. Ask a follow-up: `Turn that into a checklist for a PM.`
6. Switch to Essay mode and request a Ship 30 post about retention before acquisition.
7. Switch to Markdown artifact mode and request a one-page growth experiment brief.
8. Switch to HTML mode and request a simple executive summary card.
9. Confirm the artifact renders in the right pane and no raw code-only redirect is required.
10. Ask an unsupported question such as `What does this corpus say about my private company revenue?` and confirm the assistant acknowledges missing evidence.
