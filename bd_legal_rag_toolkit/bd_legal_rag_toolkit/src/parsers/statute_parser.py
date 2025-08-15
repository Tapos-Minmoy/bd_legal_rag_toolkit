import argparse, hashlib, json
from pathlib import Path
from bs4 import BeautifulSoup
from src.storage.db import init_db
from src.utils.text_clean import clean_whitespace

def parse_act_html(html: str):
    soup = BeautifulSoup(html, "lxml")
    title = clean_whitespace(soup.title.get_text() if soup.title else "Act")
    # Chunk by headings/sections heuristically
    chunks = []
    sec_id = 0
    for h in soup.select("h1,h2,h3,.section,.sec"):
        heading = clean_whitespace(h.get_text(" ", strip=True))
        text_parts = []
        sib = h.find_next_sibling()
        while sib and sib.name not in ["h1","h2","h3"] and "section" not in sib.get("class", []):
            text_parts.append(sib.get_text(" ", strip=True))
            sib = sib.find_next_sibling()
        text = clean_whitespace(" ".join(text_parts))
        if len(text) < 20:
            continue
        chunks.append({"heading": heading, "text": text, "section_path": f"section:{sec_id}"})
        sec_id += 1
    return title, chunks

def main(in_dir: str, db_path: str):
    con = init_db(db_path)
    cur = con.cursor()
    out_jsonl = Path(db_path).with_suffix("").parent / "statute_chunks.jsonl"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    for p in Path(in_dir).glob("*.html"):
        html = p.read_text(encoding="utf-8", errors="ignore")
        title, chunks = parse_act_html(html)
        doc_id = hashlib.sha256(p.name.encode()).hexdigest()[:16]
        cur.execute("INSERT OR REPLACE INTO documents(id,type,title,language,source_url) VALUES(?,?,?,?,?)",
                    (doc_id,"statute",title,"en", ""))
        for i, c in enumerate(chunks):
            span_id = f"{doc_id}:{i}"
            cur.execute("INSERT OR REPLACE INTO spans(doc_id, span_id, level, heading, text, page, section_path) VALUES(?,?,?,?,?,?,?)",
                        (doc_id, span_id, "section", c["heading"], c["text"], None, c["section_path"]))
            out_jsonl.open("a", encoding="utf-8").write(json.dumps({
                "doc_id": doc_id,
                "span_id": span_id,
                "title": title,
                "heading": c["heading"],
                "text": c["text"],
                "type": "statute"
            }, ensure_ascii=False) + "\n")
    con.commit()
    print("Parsed statutes into", db_path, "and", out_jsonl)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="in_dir", required=True)
    ap.add_argument("--db", dest="db_path", required=True)
    args = ap.parse_args()
    main(args.in_dir, args.db_path)
