-- ============================================================
-- Extensions
-- ============================================================
CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS vector;    -- pgvector

-- ============================================================
-- (Optional) DEMO MODE: change embedding dim to 8 for easy seeding
-- Comment this out if you already have VECTOR(1536) and real embeddings.
-- ============================================================
-- If your table exists with VECTOR(1536), this will shrink it to VECTOR(8).
-- Use only for local demo DB.
DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM information_schema.columns
    WHERE table_name='doc_chunks' AND column_name='embedding'
  ) THEN
    -- attempt an alter only if current type isn't vector(8)
    -- note: pgvector stores type as "vector"
    BEGIN
      EXECUTE 'ALTER TABLE doc_chunks ALTER COLUMN embedding TYPE vector(8)';
    EXCEPTION WHEN OTHERS THEN
      -- ignore if it fails (e.g., table doesn't exist yet, or cast issues)
      NULL;
    END;
  END IF;
END $$;

-- ============================================================
-- Tables (create only if not already present)
-- ============================================================
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename TEXT NOT NULL,
    sha256 TEXT UNIQUE NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    page_count INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    uploaded_by TEXT
);

CREATE TABLE IF NOT EXISTS doc_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_start INTEGER,
    page_end INTEGER,
    content TEXT NOT NULL,
    embedding VECTOR(8), -- demo-mode dimension
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    request_id TEXT NOT NULL,
    model TEXT,
    output_json JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_doc_chunks_docid ON doc_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_analyses_docid ON analyses(document_id);

-- Vector index (optional; works best once you have lots of chunks)
-- ivfflat needs ANALYZE and enough rows to be meaningful.
CREATE INDEX IF NOT EXISTS idx_doc_chunks_embedding
  ON doc_chunks USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 20);

-- ============================================================
-- Seed data
-- ============================================================

-- 1) Insert a demo document
WITH ins AS (
  INSERT INTO documents (filename, sha256, file_size, mime_type, page_count, uploaded_by)
  VALUES (
    'kyc_acme_holdings.pdf',
    'demo_sha256_acme_001',
    248120,
    'application/pdf',
    12,
    'hackathon_user'
  )
  ON CONFLICT (sha256) DO UPDATE SET filename = EXCLUDED.filename
  RETURNING id
)
SELECT id FROM ins;

-- 2) Insert chunks with simple 8-dim embeddings
-- Think of these embeddings as placeholders for demo.
INSERT INTO doc_chunks (document_id, page_start, page_end, content, embedding)
SELECT d.id, c.page_start, c.page_end, c.content, c.embedding
FROM documents d
CROSS JOIN LATERAL (
  VALUES
    (1, 1,
     'Company overview: ACME Holdings LLC incorporated in Delaware. Business activity: B2B payments and treasury services. Primary jurisdictions: US, UK.',
     '[0.12, 0.01, 0.08, 0.02, 0.05, 0.03, 0.04, 0.07]'::vector(8)
    ),
    (2, 2,
     'Beneficial ownership: The pack mentions 2 owners above 25%, but does not include a signed beneficial ownership declaration form. UBO verification documents are not present.',
     '[0.80, 0.10, 0.05, 0.02, 0.01, 0.03, 0.02, 0.04]'::vector(8)
    ),
    (3, 3,
     'Source of funds: Client states revenue from software subscriptions. Missing: recent bank statements and audited financials to corroborate declared source of funds.',
     '[0.60, 0.12, 0.10, 0.05, 0.04, 0.02, 0.03, 0.01]'::vector(8)
    ),
    (4, 5,
     'Sanctions & PEP screening: No explicit PEP confirmation found in the pack. No sanctions screening evidence or vendor report attached.',
     '[0.55, 0.40, 0.03, 0.01, 0.01, 0.00, 0.00, 0.00]'::vector(8)
    ),
    (5, 7,
     'Adverse media: One mention of prior regulatory inquiry in 2021. No details, outcome, or remediation evidence attached.',
     '[0.50, 0.30, 0.10, 0.05, 0.03, 0.01, 0.00, 0.01]'::vector(8)
    ),
    (6, 10,
     'CDD/EDD checklist: Missing items include beneficial ownership declaration, identity documents for UBOs, source-of-funds evidence, and PEP/sanctions screening proof.',
     '[0.85, 0.15, 0.05, 0.02, 0.02, 0.01, 0.01, 0.01]'::vector(8)
    )
) AS c(page_start, page_end, content, embedding)
WHERE d.sha256 = 'demo_sha256_acme_001';

ANALYZE doc_chunks;

-- ============================================================
-- Example 1: Top-K retrieval (RAG) for a query vector
-- ============================================================
-- In your app, :qvec will be the embedding of the user question.
-- For demo, we use a hand-made vector close to the "missing checklist" chunks.
WITH params AS (
  SELECT
    'demo_sha256_acme_001'::text AS doc_sha,
    '[0.83, 0.14, 0.05, 0.02, 0.02, 0.01, 0.01, 0.01]'::vector(8) AS qvec,
    4::int AS k
)
SELECT
  dc.id        AS chunk_id,
  dc.page_start,
  dc.page_end,
  LEFT(dc.content, 180) AS snippet,
  (dc.embedding <-> p.qvec) AS distance
FROM params p
JOIN documents d ON d.sha256 = p.doc_sha
JOIN doc_chunks dc ON dc.document_id = d.id
ORDER BY dc.embedding <-> p.qvec
LIMIT (SELECT k FROM params);

-- ============================================================
-- Example 2: “Citations payload” shape for your API response
-- ============================================================
-- This returns a minimal citations list: chunk_id + page + short quote.
WITH params AS (
  SELECT
    'demo_sha256_acme_001'::text AS doc_sha,
    '[0.83, 0.14, 0.05, 0.02, 0.02, 0.01, 0.01, 0.01]'::vector(8) AS qvec,
    3::int AS k
),
topk AS (
  SELECT dc.*
  FROM params p
  JOIN documents d ON d.sha256 = p.doc_sha
  JOIN doc_chunks dc ON dc.document_id = d.id
  ORDER BY dc.embedding <-> p.qvec
  LIMIT (SELECT k FROM params)
)
SELECT jsonb_agg(
  jsonb_build_object(
    'chunk_id', id,
    'page_start', page_start,
    'page_end', page_end,
    'quote', LEFT(content, 200)
  )
) AS citations
FROM topk;

-- ============================================================
-- Example 3: Insert a sample analysis result (what your LLM returns)
-- ============================================================
INSERT INTO analyses (document_id, request_id, model, output_json)
SELECT
  d.id,
  'req_demo_001',
  'demo-llm',
  '{
    "client_summary": "ACME Holdings LLC (DE) operates B2B payments/treasury services in US/UK.",
    "risk_flags": [
      {
        "title": "Missing beneficial ownership declaration",
        "severity": "HIGH",
        "rationale": "Pack references UBOs but lacks signed declaration and verification documents.",
        "citations": [
          {"chunk_id": "TO_FILL_BY_APP", "page_start": 2, "page_end": 2, "quote": "does not include a signed beneficial ownership declaration form..."}
        ]
      }
    ],
    "missing_items": [
      {"item": "Beneficial ownership declaration (signed)", "why_needed": "Required to confirm UBO structure and control"},
      {"item": "UBO identity documents", "why_needed": "Verification of beneficial owners"},
      {"item": "Source-of-funds evidence", "why_needed": "Corroborate declared funding sources"},
      {"item": "PEP/sanctions screening proof", "why_needed": "Demonstrate screening was performed"}
    ],
    "notes": "Assistive triage only; analyst review required."
  }'::jsonb
FROM documents d
WHERE d.sha256 = 'demo_sha256_acme_001';

-- Fetch latest analysis for the doc
SELECT a.*
FROM analyses a
JOIN documents d ON d.id = a.document_id
WHERE d.sha256 = 'demo_sha256_acme_001'
ORDER BY a.created_at DESC
LIMIT 1;
