# BD Legal RAG Toolkit

End-to-end toolkit to **crawl**, **parse**, **store**, and **embed** Bangladesh legal sources:
- **Bangladesh Code (laws)** — https://bdlaws.minlaw.gov.bd/
- **Bangladesh Gazette** (notifications/rules/S.R.O.) — https://www.dpp.gov.bd/bgpress/
- **Supreme Court of Bangladesh** (judgments & orders) — https://www.supremecourt.gov.bd/

## Quick Start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1) Ingest (choose one or all)
python -m src.fetchers.bdlaws_fetcher --out data/raw/bdlaws
python -m src.fetchers.gazette_fetcher --out data/raw/gazette --from 2023-01-01 --to 2025-08-15
python -m src.fetchers.sc_fetcher --out data/raw/supremecourt --division high_court --max 1000

# 2) Parse into normalized SQLite + JSONL
python -m src.parsers.statute_parser --in data/raw/bdlaws --db data/bronze/legal.db
python -m src.parsers.gazette_parser --in data/raw/gazette --db data/bronze/legal.db
python -m src.parsers.judgment_parser --in data/raw/supremecourt --db data/bronze/legal.db

# 3) Build chunks + embeddings + FAISS index
python -m src.index.embed --db data/bronze/legal.db --index data/index --model BAAI/bge-m3

# 4) Test a query
python -m src.app.query_demo --db data/bronze/legal.db --index data/index --q "What is the limitation for filing a writ petition?" --k 5
```

### Data model (SQLite)
- `documents(id, type, title, date, jurisdiction, language, source_url, sha256)`
- `spans(doc_id, span_id, level, heading, text, page, section_path)`
- `citations(from_doc_id, to_doc_id, kind, locator)`
- `enrichments(doc_id, key, value_json)`

> All crawlers save **raw** files under `data/raw/*` and metadata/parsed content via parsers to the SQLite DB and JSONL files in `data/parsed/*`.

### Notes
- Crawlers are **polite**: rate-limited and resumable. Adjust `--delay` as needed.
- OCR (for scanned Gazette PDFs) uses Tesseract (`ben+eng`). Install `tesseract-ocr` and language packs.
- Embeddings default to `BAAI/bge-m3` (multilingual); you can use `intfloat/multilingual-e5-base` if you prefer.
- FAISS index stores vector data; we also create JSONL `chunks.jsonl` for portability.
