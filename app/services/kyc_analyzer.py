import uuid

KEYWORDS = {
    "Beneficial ownership / UBO": ["ubo", "beneficial owner", "beneficial ownership"],
    "Source of funds": ["source of funds", "sof", "bank statement", "audited financial"],
    "PEP screening evidence": ["pep", "politically exposed"],
    "Sanctions screening evidence": ["sanctions", "ofac", "screening"],
    "Adverse media": ["adverse media", "regulatory", "inquiry", "investigation"],
}

MISSING_ITEMS = [
    ("Signed beneficial ownership declaration", ["beneficial ownership declaration", "ubo declaration", "beneficial owner declaration"]),
    ("UBO identity documents", ["passport", "driver", "identity document", "id document"]),
    ("Source-of-funds evidence (bank statements / audited financials)", ["bank statement", "audited", "financial statements", "source of funds"]),
    ("PEP screening proof", ["pep screening", "pep check", "politically exposed"]),
    ("Sanctions screening proof", ["sanctions screening", "ofac", "sanctions check"]),
]

def _find_first_citation(chunks: list[dict], terms: list[str]) -> dict | None:
    for c in chunks:
        low = c["content"].lower()
        for t in terms:
            if t in low:
                quote = c["content"]
                # keep quote short for UI
                quote = quote[:250].replace("\n", " ").strip()
                return {
                    "chunk_id": c["chunk_id"],
                    "page_start": c["page_start"],
                    "page_end": c["page_end"],
                    "quote": quote
                }
    return None

def _present(text: str, terms: list[str]) -> bool:
    low = text.lower()
    return any(t in low for t in terms)

async def analyze_kyc(document_id, all_text: str, retrieved_chunks: list[dict]) -> dict:
    # Basic summary from first retrieved chunks
    summary_seed = " ".join((c["content"][:400] for c in retrieved_chunks[:2])).strip()
    client_summary = summary_seed[:600] if summary_seed else "Summary unavailable (no extractable text)."

    # Risk flags (only if keyword appears)
    risk_flags = []
    for title, terms in KEYWORDS.items():
        if _present(all_text, terms):
            cit = _find_first_citation(retrieved_chunks, terms) or {
                "chunk_id": retrieved_chunks[0]["chunk_id"] if retrieved_chunks else "",
                "page_start": retrieved_chunks[0]["page_start"] if retrieved_chunks else None,
                "page_end": retrieved_chunks[0]["page_end"] if retrieved_chunks else None,
                "quote": (retrieved_chunks[0]["content"][:250].replace("\n", " ").strip() if retrieved_chunks else "")
            }
            risk_flags.append({
                "title": title,
                "severity": "MED",
                "rationale": f"Potential relevance detected via keyword(s): {', '.join(terms[:2])}… Review evidence.",
                "citations": [cit]
            })

    # Missing checklist: mark missing if none of the indicators present
    missing_items = []
    for item, indicators in MISSING_ITEMS:
        if not _present(all_text, indicators):
            missing_items.append({
                "item": item,
                "why_needed": "Common KYC/EDD requirement; obtain evidence or document rationale for absence."
            })

    return {
        "client_summary": client_summary,
        "risk_flags": risk_flags,
        "missing_items": missing_items,
        "notes": "Assistive triage only. Analyst review required. Output is grounded on extracted text and retrieved chunks."
    }

