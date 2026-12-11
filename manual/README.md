# Manual update

Use this only if the weekly job is blocked. Everything happens in the browser.

1. On GitHub, open **Actions**. If "Refresh list and publish" shows as disabled, choose **Enable workflow**.
2. Open `https://www.izkor.gov.il/sitemap-index.xml`.
3. Open each sitemap it lists and save it as an `.xml` file (Ctrl+S).
4. Upload the files into this folder (**Add file**, **Upload files**, commit to `main`).

The job converts them, publishes the new list and deletes the files.
