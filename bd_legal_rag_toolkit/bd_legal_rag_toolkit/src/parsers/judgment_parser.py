import argparse, hashlib, json, re
from pathlib import Path
from bs4 import BeautifulSoup
from src.storage.db import init_db
from src.utils.text_clean import clean_whitespace

def extract_paragraphs(html: str):
    soup = BeautifulSoup(html, "lxml")
    title = clean_whitespace(soup.title.get_text() if soup.title else "Judgment")
    # Simple para extraction
    paras = []
    for p in soup.select("p"):
        t = clean_whitespace(p.get_text(" ", strip=True))
        if len(t) > 40:
            paras.append(t)
    if not paras:
        body = clean_whitespace(soup.get_text(" ", strip=True))
        paras = [x for x in re.split(r"\\n{2,}", body) if len(x) > 40]
    return title, paras

def main(in_dir: str, db_path: str):
    con = init_db(db_path)
    cur = con.cursor()
    out_jsonl = Path(db_path).with_suffix("").parent / "judgment_chunks.jsonl"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    for p in Path(in_dir).glob("*.html"):
        html = p.read_text(encoding="utf-8", errors="ignore")
        title, paras = extract_paragraphs(html)
        doc_id = hashlib.sha256(p.name.encode()).hexdigest()[:16]
        cur.execute("INSERT OR REPLACE INTO documents(id,type,title,language,source_url) VALUES(?,?,?,?,?)",
                    (doc_id,"judgment",title,"en",""))
        for i, para in enumerate(paras):
            span_id = f"{doc_id}:{i}"
            cur.execute("INSERT OR REPLACE INTO spans(doc_id, span_id, level, heading, text, page, section_path) VALUES(?,?,?,?,?,?,?)",
                        (doc_id, span_id, "paragraph", None, para, None, None))
            out_jsonl.open("a", encoding="utf-8").write(json.dumps({
                "doc_id": doc_id,
                "span_id": span_id,
                "title": title,
                "text": para,
                "type": "judgment"
            }, ensure_ascii=False) + "\n")
    con.commit()
    print("Parsed judgments into", db_path, "and", out_jsonl)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="in_dir", required=True)
    ap.add_argument("--db", dest="db_path", required=True)
    args = ap.parse_args()
    main(args.in_dir, args.db_path)
