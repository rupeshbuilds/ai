CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename TEXT NOT NULL,
    sha256 TEXT UNIQUE NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    page_count INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    uploaded_by TEXT
);

CREATE TABLE doc_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_start INTEGER,
    page_end INTEGER,
    content TEXT NOT NULL,
    embedding VECTOR(1536), -- adjust if using larger embedding model
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX ON doc_chunks USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);

CREATE TABLE analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    request_id TEXT NOT NULL,
    model TEXT,
    output_json JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_analyses_docid ON analyses(document_id);
CREATE INDEX idx_analyses_requestid ON analyses(request_id);

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id),
    request_id TEXT,
    action TEXT,
    input_preview TEXT,
    output_preview TEXT,
    model TEXT,
    tokens_in INTEGER,
    tokens_out INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE VIEW v_documents_with_latest_analysis AS
SELECT d.id AS document_id,
       d.filename,
       MAX(a.created_at) AS last_analysis_time,
       a.output_json
FROM documents d
LEFT JOIN analyses a ON d.id = a.document_id
GROUP BY d.id, a.output_json;

CREATE OR REPLACE FUNCTION search_similar_chunks(doc UUID, q VECTOR, k INT)
RETURNS TABLE(id UUID, content TEXT, score FLOAT) AS $$
  SELECT id, content, 1 - (embedding <=> q) AS score
  FROM doc_chunks
  WHERE document_id = doc
  ORDER BY embedding <-> q
  LIMIT k;
$$ LANGUAGE SQL STABLE;

