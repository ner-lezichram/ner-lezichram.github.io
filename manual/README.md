# Manual update

Use this only if the weekly job is blocked.

1. In a normal browser, open `https://www.izkor.gov.il/sitemap-index.xml`.
2. Open each sitemap it lists and save it as an `.xml` file (Ctrl+S).
3. Upload the files into this folder (GitHub: Add file, then Upload files, then commit to `main`).

The job converts them, publishes the new list and deletes the files.
If the job fails, delete the uploaded files before the next weekly run.
