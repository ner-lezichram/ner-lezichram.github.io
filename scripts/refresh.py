"""Rebuild site/data and site/api/v1 from izkor's published sitemap.

    uv run python -m scripts.refresh                  fetch with a headless browser
    uv run python -m scripts.refresh a.xml b.xml      use sitemap files saved by hand

The browser runs with default settings and says it is headless. If izkor blocks it,
do not add disguises or proxies: use the saved-files route and ask the Ministry.
"""

import os
import re
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from scripts.lib import LOC, check_count, extract_soldiers, merge_stable, read_list, realign_details, write_list

SITE = "https://www.izkor.gov.il"
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "site" / "data"  # IDs only, for the QR link
API_DIR = ROOT / "site" / "api" / "v1"  # [id, name] pairs, for the card and other apps

READ_IN_PAGE = """async (path) => {
  const response = await fetch(path, { signal: AbortSignal.timeout(120000) });
  return [response.status, await response.text()];
}"""


@contextmanager
def izkor_page():
    """A browser page already on izkor, so requests made from it are the site's own kind."""
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".browsers"))
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium")
        try:
            page = browser.new_page()
            # Load a real page of the site first, then read from inside it.
            first = page.goto(f"{SITE}/robots.txt", wait_until="load", timeout=60_000)
            if not first.ok:
                raise RuntimeError(f"robots.txt returned HTTP {first.status}")
            yield page
        finally:
            browser.close()


def download():
    with izkor_page() as page:

        def read(path):
            status, text = page.evaluate(READ_IN_PAGE, path)
            if status != 200 or not re.search(r"<(urlset|sitemapindex)", text):
                raise RuntimeError(f"{path} returned HTTP {status} and no sitemap. The site may be blocking this job.")
            return text

        index = read("/sitemap-index.xml")
        return [read("/" + urlsplit(loc).path.lstrip("/")) for loc in LOC.findall(index)]


def main(files):
    xmls = [Path(f).read_text(encoding="utf-8") for f in files] if files else download()
    names = {}
    for xml in xmls:
        names.update(extract_soldiers(xml))
    found = list(names)
    previous = read_list(DATA_DIR)
    check_count(len(found), len(previous))

    merged = merge_stable(previous, found)
    today = datetime.now(timezone.utc).date().isoformat()
    write_list(DATA_DIR, merged, today)
    write_list(API_DIR, [[i, names[i]] for i in merged], today)
    realign_details(API_DIR / "details", merged)

    added = len(set(merged) - set(previous))
    print(f"{len(merged)} soldiers ({added} added, {len(previous) + added - len(merged)} removed)")


if __name__ == "__main__":
    main(sys.argv[1:])
