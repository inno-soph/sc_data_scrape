import os
import re
import json
import time
import hashlib
from pathlib import Path
from collections import deque
from urllib.parse import urlparse
from dotenv import load_dotenv
from firecrawl import Firecrawl 


MAPPING_FILE = Path("reports_index.json")        # mapping supplier -> markdown file
URLS_JSON = Path("urls_with_metadata.json")      # extracted urls and metadata
OUT_DIR = Path("processed_markdown")             # where scraped md files go
MAX_REQS_PER_MINUTE = 12                         # firecrawl rate limit
URL_PATTERN = re.compile(r'https?://[^\s)\]>,"]+') 

def dedupe_records(records):
    unique = {}
    for r in records:
        key = (r.get("supplier"), r.get("url"))
        if key not in unique:
            unique[key] = r
        else:
            if not unique[key].get("filename") and r.get("filename"):
                unique[key]["filename"] = r["filename"]
            if not unique[key].get("publishedAt") and r.get("publishedAt"):
                unique[key]["publishedAt"] = r["publishedAt"]
    return sorted(unique.values(), key=lambda x: (str(x.get("supplier", "")), str(x.get("url", ""))))

def extract_urls():
    if not MAPPING_FILE.exists():
        print(f"Missing mapping file: {MAPPING_FILE}")
        return []
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    records = []
    for entry in mapping:
        supplier = entry.get("supplier")
        filename = entry.get("filename")
        md_path = Path(filename.replace("\\", "/"))
        if not md_path.exists():
            print(f"[extract] WARN missing {md_path}")
            continue
        text = md_path.read_text(encoding="utf-8", errors="ignore")
        urls = URL_PATTERN.findall(text)
        for url in urls:
            url = url.rstrip('.,);]>"\'')
            records.append({"supplier": supplier, "url": url})
    return dedupe_records(records)

def pick_filename(url: str) -> str:
    p = urlparse(url)
    base = f"{p.netloc}{p.path or '/index'}".rstrip("/")
    base = re.sub(r"[^A-Za-z0-9]+", "-", base).strip("-").lower() or "page"
    h = hashlib.blake2s(url.encode(), digest_size=6).hexdigest()
    return f"{base[:120]}-{h}.md"
 

class RateLimiter:
    def __init__(self, max_per_minute):
        self.max = max_per_minute
        self.recent = deque()
    def wait(self):
        now = time.time()
        while self.recent and now - self.recent[0] >= 60.0:
            self.recent.popleft()
        if len(self.recent) >= self.max:
            sleep_for = 60.0 - (now - self.recent[0]) + 0.1
            time.sleep(max(0.0, sleep_for))
        self.recent.append(time.time())

def main():
    # Step 1: Extract
    extracted = extract_urls()
    existing = json.loads(URLS_JSON.read_text(encoding="utf-8")) if URLS_JSON.exists() else []
    merged = dedupe_records(existing + extracted)
    URLS_JSON.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[extract] {len(merged)} unique URLs saved to {URLS_JSON}")

    # Step 2: Scrape
    load_dotenv()
    api_key = os.getenv("FIRECRAWL_API_KEY")
    if not api_key:
        print("No FIRECRAWL_API_KEY found, skipping scrape.")
        return
    client = Firecrawl(api_key=api_key)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    limiter = RateLimiter(MAX_REQS_PER_MINUTE)

    saved = skipped = failed = 0
    for i, row in enumerate(merged, 1):
        url = row.get("url")
        if not url:
            continue
        filename = row.get("filename") or pick_filename(url)
        out_path = OUT_DIR / filename
        if out_path.exists():
            row["filename"] = filename
            skipped += 1
            print(f"[{i:03}] skip exists {filename}")
            continue
        try:
            limiter.wait()
            doc = client.scrape(url=url)
            markdown = None
            if isinstance(doc, dict):
                markdown = doc.get("markdown") or (doc.get("data") or {}).get("markdown")
            if markdown is None:
                markdown = getattr(doc, "markdown", None)
            if not markdown:
                raise RuntimeError("No markdown returned")
            out_path.write_text(f"<!-- Source: {url} -->\n\n{markdown}", encoding="utf-8")
            row["filename"] = filename
            saved += 1
            print(f"[{i:03}] saved {filename}")
        except Exception as e:
            failed += 1
            print(f"[{i:03}] fail {url} ({e})")

    URLS_JSON.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDone. Saved {saved}, Skipped {skipped}, Failed {failed}. Out dir: {OUT_DIR.resolve()}")

if __name__ == "__main__":
    main()