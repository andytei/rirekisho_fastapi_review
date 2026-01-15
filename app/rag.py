import os
import json
import uuid
import psycopg2
from app.llm_client import embed_text

DATABASE_URL = os.getenv("DATABASE_URL")


def get_conn():
    return psycopg2.connect(DATABASE_URL)


def seed_rag_from_file(json_path: str):
    with open(json_path, 'r', encoding='utf-8') as f:
        obj = json.load(f)
    title = '日文履歴書 字段+同義語 初稿'
    content = json.dumps(obj, ensure_ascii=False, indent=2)
    emb = embed_text(content)
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO rag_docs(id,title,content,embedding) VALUES (%s,%s,%s,%s)",
        (str(uuid.uuid4()), title, content, emb)
    )
    conn.commit()
    cur.close()
    conn.close()


def hnsw_topk(table: str, vec, k: int = 5):
    conn = get_conn()
    cur = conn.cursor()
    if isinstance(vec, list):
        vec_str = '[' + ','.join(map(str, vec)) + ']'
    else:
        vec_str = str(vec)
    cur.execute(
        f"SELECT id, title, content FROM {table} ORDER BY embedding <=> %s::vector LIMIT %s",
        (vec_str, k)
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "title": r[1], "content": r[2]} for r in rows]