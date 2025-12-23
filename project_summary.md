## KYC Copilot Hackathon Project Summary

### Title

**KYC Copilot: A Fast, Auditable AI Assistant for KYC/AML Triage Using FastAPI + Postgres/pgvector**

---

### 1) Problem Statement

Compliance teams (KYC/AML/KYB) spend significant time manually reviewing onboarding packs (PDFs, forms, supporting documents) to determine customer profile, verify completeness, and identify risk indicators (PEP/sanctions/adverse media, source of funds, beneficial ownership). The workflow is repetitive, slow, and error-prone:

* Analysts must read large KYC packs to extract key facts and confirm required items
* Missing items are often identified late, leading to delays and back-and-forth
* Risk flags are hard to standardize and are frequently not well-documented
* Auditability is critical: compliance decisions must be explainable and traceable to evidence

The opportunity is to build an **assistive triage system** that speeds up document review while keeping humans in control and keeping outputs grounded in cited source text.

---

### 2) Proposed Solution

**KYC Copilot** is an AI-assisted triage tool that ingests KYC packs, indexes them into a semantic search database (pgvector), and generates a structured triage report:

* **Client summary:** key customer profile facts and business context
* **Risk flags:** potential AML/PEP/sanctions/adverse-media indicators (with severity and rationale)
* **Missing items checklist:** required documents not found in the pack (UBO evidence, source of funds proof, screening reports, etc.)
* **Citations and traceability:** every important claim is tied back to source text snippets with page references
* **Audit log:** each run is recorded with request ID, timestamps, and stored output JSON

This is not an automated decision engine. It is designed to **reduce analyst time** and **improve consistency** in the early triage step.

---

### 3) Target Users and Use Cases

**Primary users**

* KYC analysts
* AML investigators (alert triage support)
* Compliance QA reviewers
* Onboarding operations teams

**Core use cases**

1. **New customer onboarding triage**: determine whether the pack is complete and identify follow-up requirements.
2. **EDD escalation support**: highlight signals that suggest higher due diligence is needed.
3. **Internal policy alignment**: generate consistent checklists and evidence trails for review and audit readiness.

---

### 4) System Architecture (Hackathon MVP)

**Tech stack**

* **FastAPI**: API server
* **PostgreSQL + pgvector**: storage + vector similarity search
* **PDF parsing**: text extraction per page
* **Chunking**: page-aware chunk creation
* **Embeddings**: stored per chunk in vector column
* **RAG retrieval**: top-K chunks retrieved for a triage query
* **Analysis generation**: structured JSON output with citations
* **Persistence**: store analysis outputs for later review

**High-level data flow**

1. Upload PDF
2. Extract text by page
3. Mask PII (optional, for privacy)
4. Chunk text and compute embeddings
5. Store chunks + embeddings in Postgres
6. For analysis: embed query → retrieve top-K chunks → generate report
7. Store report in `analyses` table

---

### 5) API Design (Core Endpoints)

1. `POST /documents/upload`

   * Upload KYC PDF, extract text, chunk, embed, store in DB
   * Returns `document_id`

2. `POST /documents/{document_id}/analyze`

   * Runs triage analysis using semantic retrieval
   * Returns JSON report + citations and stores it for audit

3. `GET /documents/{document_id}/analyses/latest`

   * Returns most recent report for review/QA

---

### 6) Data Model (Tables)

* `documents`: metadata for uploaded packs (filename, sha256, page_count, timestamps)
* `doc_chunks`: page-aware chunks with embeddings
* `analyses`: stored output JSON keyed by request ID and timestamp
* *(optional)* `audit_logs`: structured logs of prompt inputs/outputs for governance

This model supports quick MVP implementation while leaving room for production-grade enhancements (multi-tenant separation, policy versioning, retention policies).

---

### 7) Key Design Principles

1. **Grounded outputs**: major claims must reference retrieved citations.
2. **Human-in-the-loop**: tool assists triage; it does not make compliance decisions.
3. **Auditability**: every run is stored with request IDs and evidence.
4. **Privacy-aware**: PII masking before model calls is supported (or can be enforced).
5. **Fast iteration**: minimal UI and schema designed for hackathon speed without blocking future scaling.

---

### 8) Demo Scenario (3 Minutes)

1. Upload `kyc_sample.pdf`
2. Click “Analyze”
3. Show:

   * Customer summary
   * Missing item checklist (UBO docs, SOF evidence, screening proof)
   * Risk flag(s) (adverse media mention, lack of screening evidence)
4. Click a citation to show page text snippet
5. Show latest analysis retrieval + request ID audit trail

**Expected outcome:** The tool reduces manual triage time and improves consistency while maintaining traceability.

---

### 9) Risks and Constraints (Hackathon Scope)

* PDF text extraction quality varies; some PDFs produce noisy/huge text.
* Chunking must be safe against pathological cases (very long strings, broken extraction).
* For hackathon, embeddings/LLM may be mocked or simplified.
* Model hallucination risk exists; citations and refusal behavior mitigate this.

---

### 10) Roadmap After Hackathon

**Near-term improvements**

* Real LLM-based report generation with strict JSON schema + citation enforcement
* Better PDF parsing (layout-aware extraction, tables, scanned OCR fallback)
* Multi-document support per customer (pack + annexures)
* Rule-based policy engine integration (CDD vs EDD criteria)

**Enterprise-grade enhancements**

* Multi-tenant security model
* Role-based access control
* Immutable audit logs + retention policy
* Integration with case management systems
* Named entity extraction (UBOs, addresses, jurisdictions) and structured field capture

---

### Conclusion

KYC Copilot demonstrates a pragmatic approach to applying AI in fintech compliance: **assistive automation** that accelerates triage, improves consistency, and keeps outputs auditable. Using FastAPI and Postgres/pgvector enables a clean MVP that is demo-friendly and also a realistic foundation for production-hardening post-hackathon.

