# KYC Copilot

FastAPI + Postgres (pgvector) project for KYC/AML document triage:
- Upload KYC PDF
- Extract + chunk pages
- Store embeddings in pgvector
- Analyze pack (summary, missing items, risk flags) with citations
- Store analysis results for audit

## Run locally
1) Start Postgres (pgvector)
2) Set env vars from `.env.example`
3) Run:
   uvicorn app.main:app --reload --port 8080

## API
- POST /documents/upload
- POST /documents/{document_id}/analyze
- GET  /documents/{document_id}/analyses/latest

## Quick Testing (CLI) — Option 3: httpie (recommended)

If you don’t have a browser on the Linux box, you can test everything from the terminal using `httpie`.

### Install httpie
Using pip (works well for hackathon):
pip install httpie

### 1) Health check

http http://127.0.0.1:8080/health

### 2) Upload a KYC PDF

http -f POST http://127.0.0.1:8080/documents/upload file@./kyc_sample.pdf

The response will include:

* `document_id` (save it for the next calls)

Example:

{
  "document_id": "7b0e2c1b-....",
  "filename": "kyc_sample.pdf",
  "sha256": "...",
  "status": "indexed"
}

### 3) Run analysis

Replace `<DOCUMENT_ID>` with the value from the upload response:

http POST http://127.0.0.1:8080/documents/<DOCUMENT_ID>/analyze

This returns:

* `request_id`
* `analysis` JSON (client summary, missing items, risk flags, citations)

### 4) Fetch latest analysis

http http://127.0.0.1:8080/documents/<DOCUMENT_ID>/analyses/latest

### Notes

* This is a hackathon MVP. The analysis output is **assistive** and intended for triage only.
* Do **not** commit `.env` or any sensitive test documents.
