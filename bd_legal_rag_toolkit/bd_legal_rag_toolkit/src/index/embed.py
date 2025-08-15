import argparse, sqlite3, json
from pathlib import Path
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
from tqdm import tqdm

def iter_chunks(parsed_dir: Path):
    files = [
        parsed_dir / "statute_chunks.jsonl",
        parsed_dir / "gazette_chunks.jsonl",
        parsed_dir / "judgment_chunks.jsonl"
    ]
    for f in files:
        if f.exists():
            with f.open("r", encoding="utf-8") as rf:
                for line in rf:
                    yield json.loads(line)

def main(db_path: str, index_dir: str, model_name: str = "BAAI/bge-m3", batch_size: int = 64, normalize: bool = True):
    parsed_dir = Path(db_path).with_suffix("").parent
    idx_dir = Path(index_dir); idx_dir.mkdir(parents=True, exist_ok=True)

    model = SentenceTransformer(model_name)
    vecs = []
    metas = []

    batch_text = []
    batch_meta = []

    for rec in tqdm(iter_chunks(parsed_dir)):
        text = rec.get("text","").strip()
        if not text:
            continue
        batch_text.append(text)
        batch_meta.append(rec)
        if len(batch_text) >= batch_size:
            emb = model.encode(batch_text, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=normalize)
            vecs.append(emb)
            metas.extend(batch_meta)
            batch_text, batch_meta = [], []

    if batch_text:
        emb = model.encode(batch_text, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=normalize)
        vecs.append(emb)
        metas.extend(batch_meta)

    if not vecs:
        print("No chunks found to embed.")
        return

    X = np.vstack(vecs).astype('float32')
    dim = X.shape[1]
    index = faiss.IndexFlatIP(dim)  # using cosine if normalized
    index.add(X)
    faiss.write_index(index, str(idx_dir / "chunks.faiss"))

    # save metadata
    with (idx_dir / "meta.jsonl").open("w", encoding="utf-8") as wf:
        for m in metas:
            wf.write(json.dumps(m, ensure_ascii=False) + "\n")

    print("Built FAISS index with", X.shape[0], "vectors. Saved to", idx_dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", dest="db_path", required=True)
    ap.add_argument("--index", dest="index_dir", required=True)
    ap.add_argument("--model", dest="model_name", default="BAAI/bge-m3")
    ap.add_argument("--batch", dest="batch_size", type=int, default=64)
    ap.add_argument("--no-normalize", dest="normalize", action="store_false")
    args = ap.parse_args()
    main(args.db_path, args.index_dir, args.model_name, args.batch_size, args.normalize)
