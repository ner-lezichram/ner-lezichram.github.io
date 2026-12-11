# נר זיכרון

A single link that sends each visitor to the memorial page of a random fallen soldier on [izkor.gov.il](https://www.izkor.gov.il).

Only page IDs are stored here. Names, stories and photos stay on izkor, which belongs to the Ministry of Defense.

## How it works

- `site/` is the whole website, published with GitHub Pages. No server, database or analytics.
- `site/data/` holds the page IDs, 500 per file. The browser picks one ID and loads only that file.
- Every Sunday a GitHub job reads izkor's public sitemap and rebuilds `site/data/`.
- If the result looks wrong (under 25,000 pages, or more than 1% fewer than before), the job fails and the old list stays live.

## Normal operation

Nothing to do. Once a quarter, open the link a few times and check that it lands on memorial pages.

## When something breaks

| Symptom | What to do |
|---|---|
| "Run failed" email | Open the **Actions** tab and choose **Re-run jobs**. |
| It keeps failing with "may be blocking this job" | Follow [Manual update](#manual-update). Do not disguise the browser or add proxies. Ask izkor@mod.gov.il to allow the job. |
| It fails with "Count dropped" | Check izkor's sitemap. If the change is real, adjust the limits in `scripts/lib.py`. |
| The schedule is switched off | **Actions** tab, choose the workflow, then **Enable**. |
| Visitors see "דף לא נמצא" | izkor changed its addresses. Update `TARGET` in `site/redirect.js` and the pattern in `scripts/lib.py`. |
| The job fails on `runs-on` | GitHub retired the `ubuntu-24.04` image. Change it in `.github/workflows/publish.yml`. |

## Manual update

Only for when the weekly job is blocked. It needs a computer with [uv](https://docs.astral.sh/uv/).

1. In a normal browser, open `https://www.izkor.gov.il/sitemap-index.xml`, then save each sitemap it lists as an `.xml` file (Ctrl+S). Keep these files **outside** the repository: they contain names.
2. In the repository folder, run `uv run python -m scripts.refresh /path/to/sitemap-1.xml /path/to/sitemap-2.xml`.
3. Commit `site/data` and push to `main`. The push publishes it.
4. On GitHub, open **Actions** and enable the workflow if it shows as disabled. GitHub disables schedules after 60 days without activity.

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
