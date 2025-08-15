import argparse, asyncio, httpx, hashlib, time
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlencode

BASE = "https://www.supremecourt.gov.bd/web/"

async def fetch(session, url):
    for _ in range(3):
        try:
            r = await session.get(url, timeout=60)
            if r.status_code == 200:
                return r.text
        except Exception:
            await asyncio.sleep(1.2)
    return ""

async def crawl_sc(out_dir: str, division: str = "high_court", max_items: int = 500, delay: float = 1.2):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    div_id = {"appellate": "1", "high_court": "2"}.get(division, "2")
    page = 0
    saved = 0
    async with httpx.AsyncClient(headers={"User-Agent": "BD-Legal-RAG/1.0"}) as session:
        while saved < max_items:
            params = f"?div_id={div_id}&menu=00&page=judgments.php&start={page*20}"
            url = urljoin(BASE, "index.php" + params)
            html = await fetch(session, url)
            if not html:
                break
            soup = BeautifulSoup(html, "lxml")
            rows = soup.select("table tr")
            if not rows:
                break
            for a in soup.select("a[href]"):
                href = a["href"]
                if "judgment_detail" in href or "download" in href:
                    doc_url = urljoin(BASE, href)
                    detail_html = await fetch(session, doc_url)
                    if not detail_html:
                        continue
                    h = hashlib.sha256(doc_url.encode()).hexdigest()[:16]
                    (Path(out_dir) / f"{h}.html").write_text(detail_html, encoding="utf-8")
                    saved += 1
                    if saved >= max_items:
                        break
                    await asyncio.sleep(delay)
            if saved >= max_items:
                break
            page += 1
    print("Saved", saved, "judgment pages to", out_dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--division", choices=["appellate", "high_court"], default="high_court")
    ap.add_argument("--max", type=int, default=500)
    ap.add_argument("--delay", type=float, default=1.2)
    args = ap.parse_args()
    asyncio.run(crawl_sc(args.out, args.division, args.max, args.delay))
