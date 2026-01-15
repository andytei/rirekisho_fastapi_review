#!/usr/bin/env python3
import psycopg2
import json
import os
# Connect to database
conn = psycopg2.connect(os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/resumes'))
cur = conn.cursor()
# Get RAG content
cur.execute('SELECT id, title, LENGTH(content), content FROM rag_docs')
rows = cur.fetchall()
print(f"Found {len(rows)} RAG documents\n")
for row in rows:
doc_id, title, length, content = row
print(f"ID: {doc_id}")
print(f"Title: {title}")
print(f"Content length: {length} characters")
# Parse JSON
data = json.loads(content)
synonyms = data.get('synonyms', {})
print(f"Total synonym keys: {len(synonyms)}")
print(f"\nChecking for new synonyms:")
print(f" 運転免許: {'YES ✓' if '運転免許' in synonyms else 'NO ✗'}")
print(f" エンジニア: {'YES ✓' if 'エンジニア' in synonyms else 'NO ✗'}")
print(f" 営業: {'YES ✓' if '営業' in synonyms else 'NO ✗'}")
print(f" クラウド: {'YES ✓' if 'クラウド' in synonyms else 'NO ✗'}")
if '運転免許' in synonyms:
print(f"\n運転免許 synonyms: {synonyms['運転免許']}")
print(f"\nLast 10 synonym keys: {list(synonyms.keys())[-10:]}")
cur.close()
conn.close()