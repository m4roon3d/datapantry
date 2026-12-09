# Weekly picks

Every Monday, 15 new recipes are added to `picks/`: 5 for data engineers, 5 for data analysts, 5 for data
scientists. The site loads every file listed in `picks/index.json` and shows them as weekly picks.
Ramanaa's world is supply chain and logistics data (shipments, carriers, loads, lanes, EDI, freight
settlement), so at least 3 of the 15 use that kind of data.

## Steps

1. **See what exists.** `python3 tools/pantry.py titles` prints every built-in and weekly-pick title.
   Nothing new may repeat one of them or be a close variant of one.
2. **Choose 15** genuinely useful everyday tasks the pantry is thin on (look at which libraries and topics
   are underrepresented: Polars, DuckDB, SQL, Airflow, data validation, EDI/flat-file parsing, time
   series, model monitoring...). Prefer variety. Prefer recipes that run in the browser's Python
   (Pyodide 0.27: pandas 2.2, Polars 1.18, DuckDB 1.1, scikit-learn 1.6, SciPy, matplotlib, SQLAlchemy with
   SQLite, openpyxl, xlsxwriter), so Run test works on the site. PySpark, AWS and HTTP recipes are fine now
   and then.
3. **Write each recipe** in the house style: practical, complete, runnable code (10-40 lines), type hints
   where sensible, realistic column names, short comments only; engines, clients and paths are function
   parameters (no real connections at module level). 3-6 steps. A test:
   - `test.setup` runs BEFORE the code: a small, deliberately messy synthetic dataset (duplicates, nulls,
     bad values) and safe stand-ins only (in-memory SQLite or DuckDB, moto for AWS, the responses library
     for HTTP, a local SparkSession). No network, no credentials.
   - `test.checks` runs AFTER the code: 3-4 lines of `check(condition, "what this proves")`.
   - A SQL recipe sets `"kind": "sql"` and `"lib": "SQL"`; its code is the SQL itself and the harness puts
     it in `SQL = r'''...'''` between setup and checks, so setup imports duckdb and creates
     `con = duckdb.connect()` plus the tables, and checks call `con.execute(SQL)`. No MERGE.
4. **Write `picks/<YYYY-MM-DD>.json`** (today's date in India time):

   ```json
   {"weekOf": "2026-12-14", "recipes": [ ... ]}
   ```

   Each recipe has exactly: `id` ("w" + YYYYMMDD + "-" + two digits, e.g. `w20261214-01`), `title`,
   `role` ("engineer" | "analyst" | "scientist"), `lib`, `purpose` (one sentence), `params` (up to 4 short
   strings: what to change), `watch` (one sentence: the main pitfall), `code`, `steps` (array of
   `{"at": exact text from the first line of that step in the code, "text": one sentence}`), `test`
   (`{"setup": ..., "checks": ...}`), `kind` ("sql" only for SQL recipes; otherwise leave it out),
   `weekly: true`, `weekOf`, `addedAt` and `savedAt` (current time in ms since epoch).
5. **Test.** `pip install -r tools/requirements.txt` (Java is needed for PySpark), then
   `python3 tools/pantry.py check picks/<date>.json`. Every recipe must print `ok`. Fix a failing recipe,
   never by weakening its checks. After two failed fixes, replace it with a new recipe for the same role.
6. **Index.** `python3 tools/pantry.py index` rebuilds `picks/index.json`.
7. **Publish.** Commit to main ("Weekly picks, week of DD Mon YYYY") and push. The push deploys the site.
   Confirm the "Deploy to GitHub Pages" and "Checks" runs for that commit succeed.
