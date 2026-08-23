setup:
	cp .env.example .env

up:
	docker compose up --build

pull-model:
	docker compose exec ollama ollama pull llama3.2:3b

ingest:
	docker compose exec api python -m app.ingest --limit 50

test:
	cd backend && pytest
