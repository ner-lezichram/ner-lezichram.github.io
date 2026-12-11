# נר זיכרון

A single link that sends each visitor to the memorial page of a random fallen soldier on [izkor.gov.il](https://www.izkor.gov.il).

**Address (the one in the QR code):** https://ner-lezichram.github.io/

Only page IDs, names, ranks, dates of death and ages are stored here. Stories and photos stay on izkor, which belongs to the Ministry of Defense.

## How it works

- `site/` is the whole website, published with GitHub Pages. No server, database or analytics.
- `site/data/` holds the page IDs, 500 per file. The browser picks one ID and loads only that file. The QR link uses only this.
- `site/card/` is the card other apps embed, and `site/embed/` shows developers how to add it.
- `site/api/v1/` holds `[id, name]` pairs for the card and for apps with their own design. `site/api/v1/details/` adds rank, date of death and age.
- `site/card/candle.svg` is izkor's own candle drawing, which belongs to the Ministry of Defense.
- Every Sunday a GitHub job reads izkor's public sitemap and rebuilds `site/data/` and `site/api/v1/`.
- A second step then asks izkor's search service for the details, about 160 requests with pauses. The service is undocumented and may change.
- If the result looks wrong (under 25,000 pages, or more than 1% fewer than before), the job fails and the old list stays live.

## For other developers

Send them https://ner-lezichram.github.io/embed/.

Their apps depend on `/card/` and `/api/v1/`. **Do not move them or change the file format.** For a different format, add `/api/v2/` and keep `v1` working.

## Normal operation

Nothing to do. Once a quarter, open the link and `/card/` a few times and check that they lead to memorial pages.

## When something breaks

| Symptom | What to do |
|---|---|
| "Run failed" email | Open the **Actions** tab and choose **Re-run jobs**. |
| It keeps failing with "may be blocking this job" | Follow [Manual update](#manual-update). Do not disguise the browser or add proxies. Ask izkor@mod.gov.il to allow the job. |
| Only the details step fails | The link and names are fine, and the card shows what it already has. izkor's search probably changed: see `scripts/details.py`. |
| It fails with "Count dropped" | Check izkor's sitemap. If the change is real, adjust the limits in `scripts/lib.py`. |
| The schedule is switched off | **Actions** tab, choose the workflow, then **Enable**. |
| Visitors see "דף לא נמצא" | izkor changed its addresses. Update `URL_TEMPLATE` and the pattern in `scripts/lib.py`, and `TARGET` in `site/redirect.js`, then run the job. The card and apps that read `url` from `manifest.json` follow by themselves. |
| The job fails on `runs-on` | GitHub retired the `ubuntu-24.04` image. Change it in `.github/workflows/publish.yml`. |

## Manual update

Only for when the weekly job is blocked. Save izkor's sitemap files from your browser and upload them to GitHub: see [manual/README.md](manual/README.md).

## Handing this over

1. Add the new maintainer as an **owner** of the GitHub organization. Keep at least two owners, all with two-factor sign-in.
2. The new maintainer edits the `cron` line in `.github/workflows/publish.yml` once.
3. They start the job by hand (**Actions**, then **Run workflow**) and scan the printed code.

**Never rename the organization or this repository.** The printed QR code points at this address.

## Working on it locally

Needs [uv](https://docs.astral.sh/uv/). Everything stays inside this folder.

```bash
UV_MANAGED_PYTHON=1 uv sync
```

```bash
PLAYWRIGHT_BROWSERS_PATH=.browsers uv run playwright install --no-shell chromium
```

```bash
uv run python -m unittest discover -s tests -t .
```

```bash
uv run python -m scripts.refresh
```

```bash
uv run python -m http.server --bind 127.0.0.1 --directory site
```

## First-time setup

1. Push to a public repository. A repository named `<org>.github.io` gives the shortest address.
2. **Settings, Pages, Source:** choose **GitHub Actions**.
3. **Actions:** run "Refresh list and publish" by hand to confirm izkor lets GitHub's servers through.
