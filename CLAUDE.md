# Data Pantry

Ready-made, tested code recipes for data engineering, analysis and science, with Python running in the
browser. Live at https://m4roon3d.github.io/datapantry/. A sister copy runs as a claude.ai artifact
(https://claude.ai/artifact/GfeNXCYpDJgi1eYRspudvE); pantries move between the two with Export / Import
pantry. Changes to the app here are not copied to the artifact automatically.

## Layout
- `index.html`: the whole app (HTML, CSS, JS). The built-in recipes are the `const BUILTIN = [...]` JSON array.
  A user's own recipes, versions, playbooks, pins and AI key live only in their browser (localStorage).
- `py/extra/`: wheels that aren't in the Pyodide distribution (openpyxl, et_xmlfile, xlsxwriter, sqlglot).
  Pyodide 0.27.7 itself and its packages load from jsDelivr.
- `picks/`: weekly picks, one JSON file per week, listed in `picks/index.json`. See docs/weekly-picks.md.
- `health.json`: written by the monthly health check workflow. Don't edit by hand.
- `tools/pantry.py`: titles, check, index, health. `tools/requirements.txt`: libraries for the tests.

## Rules
- Never put anyone's API key, recipes or data files in the repo.
- AI features call the user's own Gemini or Anthropic key from the browser; keep both providers working.
- Recipe tests use synthetic data only and must pass with `python3 tools/pantry.py check`.
- Keep the page working at 390 px width with no sideways scroll.

## Ship
target: github-pages
merge: on-"Merge"   (weekly picks data: direct-to-main, see docs/weekly-picks.md)
checks: python3 tools/pantry.py check && python3 tools/pantry.py index && git diff --exit-code picks/index.json
preview: none; the site deploys from main
