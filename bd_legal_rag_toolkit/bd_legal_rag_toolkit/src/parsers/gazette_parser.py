import argparse, hashlib, json
from pathlib import Path
from src.storage.db import init_db
from src.utils.ocr import extract_pdf_text
from src.utils.text_clean import clean_whitespace

def split_notifications(text: str):
    # Very simple heuristic split; adjust to your Gazette layout
    parts = [t.strip() for t in text.split("গণপ্রজাতন্ত্রী বাংলাদেশ সরকার") if t.strip()]
    if len(parts) <= 1:
        # fallback: split by "Government of the People" English heading
        parts = [t.strip() for t in text.split("Government of the People's Republic of Bangladesh") if t.strip()]
    return parts

def main(in_dir: str, db_path: str):
    con = init_db(db_path)
    cur = con.cursor()
    out_jsonl = Path(db_path).with_suffix("").parent / "gazette_chunks.jsonl"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    for p in Path(in_dir).glob("*.pdf"):
        txt = extract_pdf_text(str(p), ocr=True, languages="ben+eng")
        txt = clean_whitespace(txt)
        if not txt:
            continue
        doc_id = hashlib.sha256(p.name.encode()).hexdigest()[:16]
        cur.execute("INSERT OR REPLACE INTO documents(id,type,title,language,source_url) VALUES(?,?,?,?,?)",
                    (doc_id,"gazette",p.name,"bn", ""))
        items = split_notifications(txt)
        for i, seg in enumerate(items):
            if len(seg) < 80:
                continue
            span_id = f"{doc_id}:{i}"
            cur.execute("INSERT OR REPLACE INTO spans(doc_id, span_id, level, heading, text, page, section_path) VALUES(?,?,?,?,?,?,?)",
                        (doc_id, span_id, "item", None, seg, None, None))
            out_jsonl.open("a", encoding="utf-8").write(json.dumps({
                "doc_id": doc_id,
                "span_id": span_id,
                "title": p.name,
                "text": seg,
                "type": "gazette"
            }, ensure_ascii=False) + "\n")
    con.commit()
    print("Parsed gazettes into", db_path, "and", out_jsonl)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="in_dir", required=True)
    ap.add_argument("--db", dest="db_path", required=True)
    args = ap.parse_args()
    main(args.in_dir, args.db_path)
