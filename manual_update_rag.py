#!/usr/bin/env python3
"""Manually update RAG database with the latest JSON content"""
import os
import json
import uuid
import psycopg2
import sys

# Add app to path
sys.path.insert(0, '/app')
from app.llm_client import embed_text

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@postgres:5432/resumes")
JSON_PATH = "/app/app/rag_seed/ja_rirekisho_schema_synonyms.json"


def main():
    print(f"[1] Reading JSON file: {JSON_PATH}")
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        obj = json.load(f)
    print(f"[2] JSON loaded successfully")
    synonyms = obj.get('synonyms', {})
    print(f" - Schema fields: {len(obj.get('schema', {}))}")
    print(f" - Synonym keys: {len(synonyms)}")
    print(f" - Has 運転免許: {'運転免許' in synonyms}")
    if '運転免許' in synonyms:
        print(f" - 運転免許 values: {synonyms['運転免許']}")

    print(f"\n[3] Preparing content for embedding...")
    title = '日文履歴書 字段+同義語 初稿'
    content = json.dumps(obj, ensure_ascii=False, indent=2)
    print(f" - Content length: {len(content)} characters")

    print(f"\n[4] Generating embedding...")
    emb = embed_text(content)
    print(f" - Embedding dimension: {len(emb)}")

    print(f"\n[5] Connecting to database...")
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    print(f"[6] Clearing existing RAG data...")
    cur.execute("DELETE FROM rag_docs")
    deleted = cur.rowcount
    print(f" - Deleted {deleted} rows")

    print(f"\n[7] Inserting new RAG data...")
    doc_id = str(uuid.uuid4())
    cur.execute(
        "INSERT INTO rag_docs(id, title, content, embedding) VALUES (%s, %s, %s, %s)",
        (doc_id, title, content, emb)
    )
    conn.commit()
    print(f" - Inserted document with ID: {doc_id}")

    print(f"\n[8] Verifying insertion...")
    cur.execute("SELECT COUNT(*), LENGTH(content) FROM rag_docs GROUP BY LENGTH(content)")
    rows = cur.fetchall()
    for row in rows:
        print(f" - {row[0]} document(s) with {row[1]} characters")

    print(f"\n[9] Verifying content...")
    cur.execute("SELECT content FROM rag_docs LIMIT 1")
    stored_content = cur.fetchone()[0]
    stored_obj = json.loads(stored_content)
    stored_synonyms = stored_obj.get('synonyms', {})
    print(f" - Stored synonym keys: {len(stored_synonyms)}")
    print(f" - Has 運転免許: {'運転免許' in stored_synonyms}")
    if '運転免許' in stored_synonyms:
        print(f" - 運転免許 values: {stored_synonyms['運転免許']}")
        print(f"\n✓ SUCCESS: RAG database updated with 運転免許 synonyms!")
    else:
        print(f"\n✗ ERROR: 運転免許 not found in stored data!")

    cur.close()
    conn.close()
    print(f"\n[10] Done!")


if __name__ == "__main__":
    main()