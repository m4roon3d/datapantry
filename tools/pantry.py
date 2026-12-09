#!/usr/bin/env python3
"""Data Pantry repo tools.

  python3 tools/pantry.py titles                 every recipe title (built-in + weekly picks), to avoid repeats
  python3 tools/pantry.py check picks/X.json     validate a picks file and run every test in it (exit 1 on failure)
  python3 tools/pantry.py index                  rebuild picks/index.json from the files in picks/
  python3 tools/pantry.py health                 run every testable version and write health.json

Tests are built exactly like the page's Run test: harness header, setup, the recipe
(SQL recipes as SQL = r'''...'''), checks, footer. A test passes if it exits 0 and prints "checks passed".
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = ('# ---- Data Pantry test harness: synthetic data only, safe to run anywhere ----\n'
          '_checks = 0\n'
          'def check(cond, msg):\n'
          '    global _checks\n'
          '    assert cond, "FAILED: " + msg\n'
          '    _checks += 1\n'
          '    print("✓", msg)\n')
FOOTER = '\nprint(f"\\nAll {_checks} checks passed")\n'
ROLES = {"engineer", "analyst", "scientist"}
ENV_SIGNS = re.compile(r"JAVA_HOME|Java gateway|Unable to locate a Java|Could not resolve|Temporary failure in name resolution|"
                       r"ConnectionError|Max retries exceeded|\bivy\b|Maven|No space left", re.I)


def builtin() -> list[dict]:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    start = html.index("const BUILTIN = ") + len("const BUILTIN = ")
    end = html.index(";\nconst TEST_HEADER", start)
    return json.loads(html[start:end])


def pick_files() -> list[Path]:
    return sorted(p for p in (ROOT / "picks").glob("*.json") if p.name != "index.json")


def picks() -> list[dict]:
    out = []
    for p in pick_files():
        out += json.loads(p.read_text(encoding="utf-8")).get("recipes", [])
    return out


def versions(r: dict) -> list[tuple[str, dict]]:
    """(label, tab) for the recipe's own code and every variant that has a test."""
    tabs = [("main", {"kind": r.get("kind", "py"), "code": r["code"], "test": r.get("test")})]
    tabs += [(v.get("label", f"v{i}"), v) for i, v in enumerate(r.get("variants") or [])]
    return [(label, t) for label, t in tabs
            if t.get("kind") != "excel" and t.get("test") and (t["test"].get("setup") or t["test"].get("checks"))]


def harness(tab: dict) -> str:
    body = "SQL = r'''\n" + tab["code"] + "\n'''" if tab.get("kind") == "sql" else tab["code"]
    t = tab["test"]
    return (HEADER + (t.get("setup") + "\n" if t.get("setup") else "") +
            "\n# ---- recipe ----\n" + body + "\n\n# ---- checks ----\n" + (t.get("checks") or "") + "\n" + FOOTER)


def run(tab: dict, timeout: int = 300) -> tuple[str, str]:
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "test_recipe.py"
        f.write_text(harness(tab), encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, str(f)], cwd=d, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "fail", f"timed out after {timeout} s"
    out = (p.stdout + "\n" + p.stderr).strip()
    if p.returncode == 0 and "checks passed" in p.stdout:
        return "pass", ""
    return ("skip" if ENV_SIGNS.search(out) else "fail"), out[-600:]


def validate(r: dict, seen: set[str]) -> list[str]:
    errs = []
    for k in ("id", "title", "role", "lib", "purpose", "code", "steps", "test", "weekOf"):
        if not r.get(k):
            errs.append(f"missing {k}")
    if r.get("role") not in ROLES:
        errs.append("role must be engineer, analyst or scientist")
    if not re.fullmatch(r"w\d{8}-\d{2}", str(r.get("id", ""))):
        errs.append("id must look like w20261214-01")
    if r.get("id") in seen:
        errs.append("duplicate id")
    if r.get("kind") not in (None, "sql"):
        errs.append('kind must be "sql" or left out')
    if r.get("kind") == "sql" and re.search(r"\bMERGE\b", r.get("code", ""), re.I):
        errs.append("avoid MERGE (the browser's DuckDB is too old for it)")
    # every step's anchor must appear in the code, in order
    pos, lines = -1, str(r.get("code", "")).split("\n")
    for s in r.get("steps") or []:
        at = str(s.get("at", "")).strip()
        hit = next((i for i in range(pos + 1, len(lines)) if at and at in lines[i]), None)
        if hit is None:
            errs.append(f"step anchor not found in order: {at[:50]!r}")
        else:
            pos = hit
    return errs


def cmd_titles() -> None:
    for r in builtin() + picks():
        print(r["title"])


def cmd_check(paths: list[str]) -> int:
    known = {r["id"] for r in picks()}
    bad = 0
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        recipes = data.get("recipes", [])
        if not data.get("weekOf") or not isinstance(recipes, list):
            print(f"{path}: needs weekOf and a recipes list"); bad += 1; continue
        seen: set[str] = set()
        others = known - {r.get("id") for r in recipes}
        for r in recipes:
            errs = validate(r, seen | others)
            seen.add(r.get("id"))
            for label, tab in versions(r):
                status, out = run(tab)
                if status != "pass":
                    errs.append(f"{label} test {status}: {out.splitlines()[-1] if out else ''}")
            print(("FAIL " if errs else "ok   ") + f"{r.get('id')} {r.get('title', '')[:60]}" + ("".join("\n       " + e for e in errs)))
            bad += bool(errs)
    print(f"\n{bad} problem(s)")
    return 1 if bad else 0


def cmd_index() -> None:
    weeks = []
    for p in pick_files():
        d = json.loads(p.read_text(encoding="utf-8"))
        weeks.append({"weekOf": d.get("weekOf"), "file": p.name, "count": len(d.get("recipes", []))})
    weeks.sort(key=lambda w: w["weekOf"] or "", reverse=True)
    (ROOT / "picks" / "index.json").write_text(json.dumps({"weeks": weeks}, indent=1) + "\n", encoding="utf-8")
    print(f"{len(weeks)} week(s), {sum(w['count'] for w in weeks)} recipes")


def cmd_health() -> None:
    def ver(pkg):
        try:
            return metadata.version(pkg)
        except metadata.PackageNotFoundError:
            return None
    results, n_pass, total = {}, 0, 0
    for r in builtin() + picks():
        for label, tab in versions(r):
            status, out = run(tab)
            key = f"{r['id']}|{label}"
            entry = {"status": status, "title": r["title"], "label": label}
            if status != "pass":
                entry["error"] = out
                entry["cause"] = ("The test environment couldn't run it (see the error), not necessarily the recipe."
                                  if status == "skip" else "The test failed on the latest library versions; the error shows where.")
            results[key] = entry
            if status != "skip":
                total += 1
                n_pass += status == "pass"
            print(f"{status:4}  {key}")
    env = {"python": sys.version.split()[0]} | {k.replace("-", "_"): ver(k) for k in ("pandas", "polars", "scikit-learn", "duckdb", "pyspark")}
    health = {"checkedAt": int(time.time() * 1000), "env": env, "total": total, "passed": n_pass, "results": results}
    (ROOT / "health.json").write_text(json.dumps(health, indent=1) + "\n", encoding="utf-8")
    print(f"\n{n_pass} of {total} passed; {sum(v['status'] == 'skip' for v in results.values())} skipped")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        fails = [f"- **{v['title']}** ({v['label']}): {v['error'].splitlines()[-1] if v.get('error') else ''}" for v in results.values() if v["status"] == "fail"]
        Path(summary).write_text(f"## Data Pantry health check\n\n{n_pass} of {total} tests passed on pandas {env['pandas']}, Polars {env['polars']}, DuckDB {env['duckdb']}.\n\n" + ("\n".join(fails) or "No failures.") + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in {"titles", "check", "index", "health"}:
        print(__doc__); sys.exit(2)
    if a[0] == "titles": cmd_titles()
    elif a[0] == "check": sys.exit(cmd_check(a[1:] or [str(p) for p in pick_files()]))
    elif a[0] == "index": cmd_index()
    else: cmd_health()
