# FabFunnel product analytics dashboard

Source for the claude.ai dashboard "FabFunnel product analytics" (Website and App from PostHog, Pre-app from Microsoft Clarity).
The dashboard itself lives in claude.ai as a Data dashboard; this folder is what it is built from.

| File | What it is |
|---|---|
| `queries.py` | Every PostHog query, in one place, with the shared filters (hosts, scanner paths, module map) |
| `cmd.py` | Turns a query into the PostHog connector command the dashboard stores |
| `page/` | The page: `index.html` (generated), `style.css`, `core.js`, `calcs.js`, `page.js` |
| `build_page.py` | Writes `page/index.html`. All fixed words of the page are here |
| `build_docs.py` | Writes the dashboard's store documents to `out/docs/` (datasets, settings, page files) |
| `clarity_sync.py`, `clarity_plan.py` | Turn one day of Clarity export into the Pre-app rows, and work out what to write and delete |
| `clarity_routine_prompt.txt` | The instructions the nightly scheduled task runs (23:41 India time) |

To change the page: edit, run `python3 build_page.py` then `python3 build_docs.py`, and write the changed documents from `out/docs/` to the dashboard's store.
`out/` holds query results and built documents and is not committed.

Limits that are this page's own (not a standard) are in `FF.LIMITS` at the top of `page/core.js`.
