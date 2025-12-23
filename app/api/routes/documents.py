import os
import uuid
import hashlib
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.models.document import Document
from app.models.chunk import DocChunk
from app.models.analysis import Analysis

from app.services.pdf_extract import extract_pages
from app.services.chunking import chunk_pages
from app.services.pii import mask_pii
from app.services.embeddings import embed_texts
from app.services.rag import top_k_chunks
from app.services.kyc_analyzer import analyze_kyc

router = APIRouter(prefix="/documents", tags=["documents"])

def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Save upload
    tmp_name = f"{uuid.uuid4()}_{file.filename}"
    tmp_path = os.path.join(settings.UPLOAD_DIR, tmp_name)
    raw = await file.read()
    with open(tmp_path, "wb") as f:
        f.write(raw)

    sha = _sha256_file(tmp_path)

    # If already exists, return existing doc_id
    existing = await db.execute(select(Document).where(Document.sha256 == sha))
    doc = existing.scalar_one_or_none()
    if doc:
        return {"document_id": str(doc.id), "filename": doc.filename, "sha256": doc.sha256, "status": "exists"}

    # Extract + chunk (PDF only in this MVP)
    if (file.content_type or "").lower() not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="MVP supports PDF uploads only.")

    pages, page_count = extract_pages(tmp_path)
    print("Page Count :",page_count)
    chunks = chunk_pages(pages)

    print("Chunk Count :",len(chunks))
    if not chunks:
        raise HTTPException(status_code=400, detail="No extractable text found in PDF.")

    # Mask PII before embedding + storing (optional: store raw separately later)
    masked_texts = [mask_pii(c["content"]) for c in chunks]
    print("Masked text length :",len(masked_texts));

    # Embed
    vectors = await embed_texts(masked_texts)
    print("Vector length :",len(vectors));

    # Insert document
    doc = Document(
        filename=file.filename,
        sha256=sha,
        file_size=len(raw),
        mime_type=file.content_type,
        page_count=page_count,
        uploaded_by="hackathon_user",
    )
    db.add(doc)
    await db.flush()  # get doc.id

    # Insert chunks
    for c, v in zip(chunks, vectors):
        db.add(DocChunk(
            document_id=doc.id,
            page_start=c["page_start"],
            page_end=c["page_end"],
            content=masked_texts.pop(0),
            embedding=v,
        ))

    await db.commit()
    print("Document Id :",doc.id, ", filename :",doc.filename)

    return {"document_id": str(doc.id), "filename": doc.filename, "sha256": doc.sha256, "status": "indexed"}


@router.post("/{document_id}/analyze")
async def analyze_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    # Validate doc exists
    res = await db.execute(select(Document).where(Document.id == document_id))
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Build a “KYC triage query” vector (demo) and retrieve top chunks
    kyc_query = "Summarize the customer profile, identify KYC missing items, and flag AML/PEP/sanctions/adverse media risks with citations."
    qvec = (await embed_texts([kyc_query]))[0]

    retrieved = await top_k_chunks(db, document_id, qvec, k=6)

    # Pull full doc text (for missing-check heuristics). Hackathon-scale OK.
    all_chunks = (await db.execute(
        select(DocChunk.content).where(DocChunk.document_id == document_id)
    )).scalars().all()
    all_text = "\n".join(all_chunks)

    # Produce analysis JSON
    output = await analyze_kyc(document_id, all_text, retrieved)

    # Persist analysis
    req_id = f"req_{uuid.uuid4().hex[:12]}"
    a = Analysis(
        document_id=document_id,
        request_id=req_id,
        model="demo-heuristic-v1",
        output_json=output
    )
    db.add(a)
    await db.commit()

    return {"document_id": document_id, "request_id": req_id, "analysis": output}


@router.get("/{document_id}/analyses/latest")
async def latest_analysis(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Document).where(Document.id == document_id))
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    res = await db.execute(
        select(Analysis)
        .where(Analysis.document_id == document_id)
        .order_by(Analysis.created_at.desc())
        .limit(1)
    )
    a = res.scalar_one_or_none()
    if not a:
        return {"document_id": document_id, "latest": None}

    return {
        "document_id": document_id,
        "latest": {
            "analysis_id": str(a.id),
            "request_id": a.request_id,
            "model": a.model,
            "created_at": str(a.created_at),
            "output_json": a.output_json,
        }
    }

