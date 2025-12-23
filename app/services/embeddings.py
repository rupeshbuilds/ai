import hashlib
from app.core.config import settings

def _hash_to_floats(s: str, dim: int) -> list[float]:
    # Repeat hash bytes to fill dim, map to [0,1)
    h = hashlib.sha256(s.encode("utf-8")).digest()
    vals = []
    i = 0
    while len(vals) < dim:
        b = h[i % len(h)]
        vals.append((b / 255.0))
        i += 1
    return vals

async def embed_texts(texts: list[str]) -> list[list[float]]:
    dim = settings.EMBEDDING_DIM
    return [_hash_to_floats(t[:2000], dim) for t in texts]  # cap to keep stable

