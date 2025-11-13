"""
Mistral Retrieval (simulated) over a FAISS index.
We keep dependencies minimal and self-contained by using a simple hashing-based embedding.
"""
import os
import json
import re
import numpy as np
import faiss
from typing import List

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT, "data")
INDEX_PATH = os.path.join(DATA_DIR, "faiss.index")
META_PATH = os.path.join(DATA_DIR, "meta.json")

def _normalize_text(t: str) -> str:
    t = t.lower()
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t

def _hash_embed(text: str, dim: int = 384) -> np.ndarray:
    """
    Very lightweight, deterministic embedding without external models.
    Uses hashing of tokens into a fixed-size vector (sign random projection idea).
    """
    rng = np.random.default_rng(42)  # stable base
    # Create stable token-specific seeds via md5
    vec = np.zeros(dim, dtype=np.float32)
    for tok in _normalize_text(text).split():
        h = int.from_bytes(bytes.fromhex(__import__("hashlib").md5(tok.encode()).hexdigest())[:4], "big")
        rng2 = np.random.default_rng(h)
        # random +/- 1 assignment for each dimension
        vec += (rng2.integers(0, 2, size=dim)*2 - 1).astype(np.float32)
    # L2 normalize
    n = np.linalg.norm(vec) + 1e-9
    return (vec / n).astype(np.float32)

def _gather_corpus() -> List[str]:
    corpus = []
    # main raw data
    raw_path = os.path.join(DATA_DIR, "workout_data.txt")
    if os.path.exists(raw_path):
        with open(raw_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    corpus.append(line)

    # example plans
    plans_dir = os.path.join(ROOT, "backend", "workout_plans")
    for name in ("cardio.txt", "strength.txt"):
        p = os.path.join(plans_dir, name)
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                txt = f.read().strip()
            # split by paragraphs
            for chunk in re.split(r"\n{2,}", txt):
                chunk = chunk.strip()
                if chunk:
                    corpus.append(chunk)

    # dedupe
    seen = set()
    deduped = []
    for c in corpus:
        key = _normalize_text(c)
        if key not in seen:
            seen.add(key)
            deduped.append(c)
    return deduped

def build_index():
    os.makedirs(DATA_DIR, exist_ok=True)
    corpus = _gather_corpus()
    if not corpus:
        raise RuntimeError("Corpus is empty. Add data/workout_data.txt or backend/workout_plans/*.txt")

    dim = 384
    xb = np.stack([_hash_embed(doc, dim) for doc in corpus], axis=0)
    index = faiss.IndexFlatIP(dim)
    # normalize vectors for cosine similarity using inner product
    faiss.normalize_L2(xb)
    index.add(xb)

    faiss.write_index(index, INDEX_PATH)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump({"docs": corpus}, f, ensure_ascii=False, indent=2)

def ensure_faiss_ready():
    if not (os.path.exists(INDEX_PATH) and os.path.exists(META_PATH)):
        build_index()

def _load_index_and_meta():
    index = faiss.read_index(INDEX_PATH)
    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)
    return index, meta

def search_workouts(query: str, top_k: int = 4) -> List[str]:
    ensure_faiss_ready()
    index, meta = _load_index_and_meta()
    qv = _hash_embed(query)
    qv = qv.reshape(1, -1)
    faiss.normalize_L2(qv)
    scores, ids = index.search(qv, top_k)
    docs = meta["docs"]
    out = []
    for i in ids[0]:
        if i >= 0 and i < len(docs):
            out.append(docs[i])
    return out
