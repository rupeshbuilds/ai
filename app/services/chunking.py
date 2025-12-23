import time

def chunk_pages(pages: list[dict], max_chars: int = 1800, overlap: int = 200) -> list[dict]:
    if overlap >= max_chars:
        raise ValueError(f"overlap ({overlap}) must be < max_chars ({max_chars})")

    chunks: list[dict] = []

    for p in pages:
        page_no = p.get("page")
        text = (p.get("text") or "").strip()
        if not text:
            continue

        start = 0
        n = len(text)

        # Debug: detect pathological page size
        if n > 2_000_000:
            print(f"[WARN] page {page_no} text is huge: {n} chars. Truncating for demo.")
            text = text[:2_000_000]
            n = len(text)

        while start < n:
            end = min(n, start + max_chars)
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "page_start": page_no,
                    "page_end": page_no,
                    "content": chunk_text,
                })

            # ✅ guaranteed forward progress:
            next_start = end - overlap
            if next_start <= start:
                next_start = end  # force progress even if overlap is weird
            start = next_start

    return chunks


def chunk_pages_debug(pages, max_chars=1800, overlap=200):
    t0 = time.perf_counter()
    total_chunks = 0

    for i, p in enumerate(pages, start=1):
        page_no = p.get("page")
        text = (p.get("text") or "")
        print(f"[chunk] page {page_no} ({i}/{len(pages)}) len={len(text)}")
        page_t0 = time.perf_counter()

        # run chunking for one page
        _ = chunk_pages([p], max_chars=max_chars, overlap=overlap)
        total_chunks += len(_)

        print(f"[chunk] page {page_no} produced {len(_)} chunks in {round(time.perf_counter()-page_t0,3)}s")

        # watchdog: if a page takes too long, stop and dump context
        if time.perf_counter() - page_t0 > 3:
            print(f"[WARN] page {page_no} chunking slow. head={text[:200]!r}")
            break

    print("Total chunks:", total_chunks, "total time:", round(time.perf_counter() - t0, 3), "s")


def chunk_pages_1(pages: list[dict], max_chars: int = 1800, overlap: int = 200) -> list[dict]:
    chunks: list[dict] = []
    for p in pages:
        text = (p["text"] or "").strip()
        if not text:
            continue

        start = 0
        while start < len(text):
            end = min(len(text), start + max_chars)
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "page_start": p["page"],
                    "page_end": p["page"],
                    "content": chunk_text,
                })
            start = max(0, end - overlap)
    return chunks

