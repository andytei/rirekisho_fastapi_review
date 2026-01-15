PROJECT?=rirekisho-fastapi-review
COMPOSE=docker compose
.PHONY: up down restart logs ps init-db seed-rag pull-embed pull-coder wipe
up:
$(COMPOSE) up -d --build
down:
$(COMPOSE) down
restart:
$(COMPOSE) restart
logs:
$(COMPOSE) logs -f --tail=200
ps:
$(COMPOSE) ps
init-db:
docker exec -i postgres psql -U postgres -d resumes -f /docker-entrypoint-initdb.d/02_init.sql
seed-rag:
docker exec -i postgres psql -U postgres -d resumes -c "TRUNCATE TABLE rag_docs;"
docker exec -i rirekisho_review_app python -c "from app.rag import seed_rag_from_file; seed_rag_from_file('app/rag_seed/ja_rirekisho_schema_synonyms.json'); print('RAG seeding complete!')"
check-rag:
docker exec -i rirekisho_review_app python /app/check_rag.py
pull-embed:
curl -sS http://localhost:11434/api/pull -d '{"name":"nomic-embed-text"}'
pull-coder:
curl -sS http://localhost:11434/api/pull -d '{"name":"qwen2.5-coder:3b"}'
wipe:
$(COMPOSE) down -v