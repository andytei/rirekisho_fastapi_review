CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS candidates (
id uuid PRIMARY KEY,
raw_json jsonb,
normalized_json jsonb,
source_file text,
created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS candidate_docs (
id uuid PRIMARY KEY,
candidate_id uuid REFERENCES candidates(id),
content text,
embedding vector(768)
);
CREATE INDEX IF NOT EXISTS candidate_docs_embedding_idx ON candidate_docs USING hnsw (embedding vector_cosine_ops);
CREATE TABLE IF NOT EXISTS rag_docs (
id uuid PRIMARY KEY,
title text,
content text,
embedding vector(768)
);
CREATE INDEX IF NOT EXISTS rag_docs_embedding_idx ON rag_docs USING hnsw (embedding vector_cosine_ops);
CREATE TABLE IF NOT EXISTS candidate_revisions (
revision_id uuid PRIMARY KEY,
candidate_id uuid REFERENCES candidates(id) ON DELETE CASCADE,
raw_json jsonb,
normalized_json jsonb,
edited_by text,
edited_at timestamptz DEFAULT now()
);