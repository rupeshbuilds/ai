from sqlalchemy import text

def _vector_literal(vec: list[float]) -> str:
    # Postgres vector literal format: '[0.1,0.2,...]'
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"

async def top_k_chunks(session, document_id, query_vec: list[float], k: int = 6) -> list[dict]:
    sql = text("""
        SELECT id::text AS chunk_id, page_start, page_end, content
        FROM doc_chunks
        WHERE document_id = :doc_id AND embedding IS NOT NULL
        ORDER BY embedding <-> (:qvec)::vector
        LIMIT :k
    """)
    rows = (await session.execute(sql, {
        "doc_id": str(document_id),
        "qvec": _vector_literal(query_vec),
        "k": k
    })).mappings().all()
    return [dict(r) for r in rows]

