"""Rebuild site/api/v1/details (rank, date of death, age) from izkor's search service.

    uv run python -m scripts.details

Run after scripts.refresh. It asks for the same lists the site's advanced search shows,
split by year, with a pause between requests. If it fails, the old details stay, and the
QR link and names are unaffected. If izkor blocks it, do not add disguises or proxies.
"""

from datetime import datetime, timezone

from scripts.lib import collect_records, read_list, write_details
from scripts.refresh import API_DIR, izkor_page

FIRST_YEAR = 1800
PAUSE_MS = 700

SEARCH_IN_PAGE = """async (body) => {
  const response = await fetch('/search/api/person/search', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body), signal: AbortSignal.timeout(60000),
  });
  return [response.status, response.ok ? await response.json() : null];
}"""


def main():
    from playwright.sync_api import Error as BrowserError

    ids = [soldier_id for soldier_id, _ in read_list(API_DIR)]
    if not ids:
        raise SystemExit("No list yet. Run scripts.refresh first.")
    with izkor_page() as page:

        def search(low, high, number):
            body = {"full_name": "", "death_date": low, "death_date_to": high, "page": number}
            for attempt in (1, 2, 3):
                page.wait_for_timeout(PAUSE_MS * attempt * attempt)
                try:  # a timeout, network error or a reply that is not JSON is retried too
                    status, result = page.evaluate(SEARCH_IN_PAGE, body)
                    if status == 200:
                        return result["metadata"]["totalResults"], result["data"]
                    problem = f"HTTP {status}"
                except (BrowserError, KeyError, TypeError) as error:
                    problem = str(error).splitlines()[0]
            raise RuntimeError(f"Search for {low}-{high} page {number} failed: {problem}")

        details = collect_records(search, FIRST_YEAR, datetime.now(timezone.utc).year + 1)
    covered = write_details(API_DIR / "details", ids, details)
    print(f"Details for {covered} of {len(ids)} soldiers")


if __name__ == "__main__":
    main()
