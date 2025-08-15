import argparse, asyncio, httpx, hashlib, os
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
import dateparser
import re
import time

BASE = "https://www.dpp.gov.bd/bgpress/"

async def get(session, url):
    for _ in range(3):
        try:
            r = await session.get(url, timeout=60)
            if r.status_code == 200:
                return r.text
        except Exception:
            await asyncio.sleep(1.5)
    return ""

async def download_file(session, url, out_path):
    for _ in range(3):
        try:
            r = await session.get(url, timeout=120)
            if r.status_code == 200:
                out_path.write_bytes(r.content)
                return True
        except Exception:
            await asyncio.sleep(1.5)
    return False

async def crawl_gazette(out_dir: str, date_from: str, date_to: str, delay: float = 1.2):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(headers={"User-Agent": "BD-Legal-RAG/1.0"}) as session:
        # Use archive pages for ordinary & extraordinary gazettes
        archives = [
            "index.php/document/gazettes/140",
            "index.php/document/extraordinary_gazettes/285"
        ]
        for arc in archives:
            url = urljoin(BASE, arc)
            html = await get(session, url); await asyncio.sleep(delay)
            if not html: 
                continue
            soup = BeautifulSoup(html, "lxml")
            # naive: find all links to PDFs
            for a in soup.select("a[href$='.pdf']"):
                href = urljoin(BASE, a["href"])
                # Try to parse a date from nearby text or the filename
                text = a.get_text(" ", strip=True)
                m = re.search(r"(\\d{1,2}\\s+\\w+\\s+\\d{4}|\\d{4}-\\d{2}-\\d{2})", text)
                if m:
                    d = dateparser.parse(m.group(0))
                else:
                    d = None
                if d:
                    if date_from and d < datetime.fromisoformat(date_from):
                        continue
                    if date_to and d > datetime.fromisoformat(date_to):
                        continue
                fname = hashlib.sha256(href.encode()).hexdigest()[:16] + ".pdf"
                outp = Path(out_dir) / fname
                if outp.exists():
                    continue
                ok = await download_file(session, href, outp)
                if ok:
                    (Path(out_dir) / "manifest.tsv").open("a", encoding="utf-8").write(f"{href}\\t{outp.name}\\t{d}\\n")
                    await asyncio.sleep(delay)
    print("Done. Saved PDFs to", out_dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--from", dest="date_from", default=None, help="YYYY-MM-DD")
    ap.add_argument("--to", dest="date_to", default=None, help="YYYY-MM-DD")
    ap.add_argument("--delay", type=float, default=1.2)
    args = ap.parse_args()
    asyncio.run(crawl_gazette(args.out, args.date_from, args.date_to, args.delay))
