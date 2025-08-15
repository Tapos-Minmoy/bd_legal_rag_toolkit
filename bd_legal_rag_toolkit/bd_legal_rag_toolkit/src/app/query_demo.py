import argparse, json
from pathlib import Path
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

def load_meta(meta_path: str):
    arr = []
    with open(meta_path, "r", encoding="utf-8") as f:
        for line in f:
            arr.append(json.loads(line))
    return arr

def search(index_path: str, meta_path: str, model_name: str, query: str, k: int = 5, normalize: bool = True):
    index = faiss.read_index(index_path)
    metas = load_meta(meta_path)
    model = SentenceTransformer(model_name)
    q = model.encode([query], convert_to_numpy=True, normalize_embeddings=normalize).astype('float32')
    D, I = index.search(q, k)
    results = []
    for rank, (score, idx) in enumerate(zip(D[0], I[0]), start=1):
        m = metas[idx]
        results.append({"rank": rank, "score": float(score), "meta": m})
    return results

def main(db_path: str, index_dir: str, q: str, k: int):
    model_name = "BAAI/bge-m3"
    idx = str(Path(index_dir) / "chunks.faiss")
    meta = str(Path(index_dir) / "meta.jsonl")
    out = search(idx, meta, model_name, q, k)
    for r in out:
        print(f"[{r['rank']}] score={r['score']:.3f} type={r['meta'].get('type')} title={r['meta'].get('title')}")
        print(r['meta'].get('text','')[:350])
        print("-"*80)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", dest="db_path", required=True)
    ap.add_argument("--index", dest="index_dir", required=True)
    ap.add_argument("--q", dest="q", required=True)
    ap.add_argument("--k", dest="k", type=int, default=5)
    args = ap.parse_args()
    main(args.db_path, args.index_dir, args.q, args.k)
