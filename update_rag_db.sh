#!/bin/bash
set -e
echo "======================================"
echo "Updating RAG Database"
echo "======================================"
cd /home/ubuntu/workspace/rirekisho_fastapi_review_v2
echo ""
echo "[1] Checking containers..."
docker-compose ps
echo ""
echo "[2] Truncating rag_docs table..."
docker-compose exec -T postgres psql -U postgres -d resumes -c "TRUNCATE TABLE rag_docs;" || echo "Table already empty or error"
echo ""
echo "[3] Restarting app to trigger RAG seed..."
docker-compose restart app
echo ""
echo "[4] Waiting for app to start..."
sleep 8
echo ""
echo "[5] Checking logs..."
docker-compose logs --tail=20 app | grep -E "(STARTUP|RAG|embed)"
echo ""
echo "[6] Verifying RAG data..."
docker-compose exec -T app python3 << 'PYEOF'
import psycopg2, json, os
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()
cur.execute('SELECT COUNT(*), MAX(LENGTH(content)) FROM rag_docs')
count, max_len = cur.fetchone()
print(f"RAG documents: {count}, Max content length: {max_len}")
if count > 0:
cur.execute('SELECT content FROM rag_docs LIMIT 1')
content = cur.fetchone()[0]
data = json.loads(content)
synonyms = data.get('synonyms', {})
print(f"Synonym keys: {len(synonyms)}")
test_keys = ['運転免許', 'エンジニア', '営業', 'クラウド', 'データ分析']
for key in test_keys:
status = '✓' if key in synonyms else '✗'
print(f" {status} {key}")
if key in synonyms and key == '運転免許':
print(f" Values: {synonyms[key]}")
cur.close()
conn.close()
PYEOF
echo ""
echo "======================================"
echo "Update Complete!"
echo "======================================"