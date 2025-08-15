import asyncio, httpx, hashlib, time, argparse
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from typing import List
import json

BASE = "https://bdlaws.minlaw.gov.bd/"

async def fetch(session, url):
    for _ in range(3):
        try:
            r = await session.get(url, timeout=30)
            if r.status_code == 200:
                return r.text
        except Exception:
            await asyncio.sleep(1.0)
    return ""

async def crawl_bdlaws(out_dir: str, delay: float = 1.2):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    index_url = urljoin(BASE, "")
    async with httpx.AsyncClient(headers={"User-Agent": "BD-Legal-RAG/1.0"}) as session:
        html = await fetch(session, index_url)
        if not html:
            print("Failed to fetch index")
            return

        soup = BeautifulSoup(html, "lxml")
        # Heuristic: discover links to acts' listing pages
        # (Site structure may change; adjust selectors accordingly.)
        links = set()
        for a in soup.select("a[href]"):
            href = a["href"]
            if "Act-" in href or "act-" in href or "laws-of-bangladesh" in href:
                links.add(urljoin(BASE, href))

        # Fallback: manually add chronological index if found
        links.add("https://bdlaws.minlaw.gov.bd/act-list-chronological.html")

        for u in sorted(links):
            print("Listing:", u)
            txt = await fetch(session, u); await asyncio.sleep(delay)
            if not txt: 
                continue
            lsoup = BeautifulSoup(txt, "lxml")
            for a in lsoup.select("a[href]"):
                h = a["href"]
                # Likely an Act page
                if h.endswith(".html") and ("act-" in h or "Act-" in h):
                    act_url = urljoin(BASE, h)
                    print("Act:", act_url); await asyncio.sleep(delay)
                    act_html = await fetch(session, act_url)
                    if not act_html: 
                        continue
                    sha = hashlib.sha256(act_url.encode()).hexdigest()[:16]
                    p = Path(out_dir) / f"{sha}.html"
                    p.write_text(act_html, encoding="utf-8")
    print("Done. Saved HTML pages to", out_dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--delay", type=float, default=1.2)
    args = ap.parse_args()
    asyncio.run(crawl_bdlaws(args.out, args.delay))
