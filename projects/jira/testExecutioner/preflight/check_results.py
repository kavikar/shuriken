"""Preflight check for a results file before it is uploaded to Xray. Read-only, no network.

    python preflight/check_results.py RESULTS.(csv|json) TE_EXPORT.json [--allow-unmatched]

RESULTS is the file results-uploader.ts would upload (same CSV aliases, same JSON shape).
TE_EXPORT is the output of `npm run status-list -- --te <TE> --export json`.

It reports, and exits 1 on:
- result keys that are not test runs in the TE (wrong TE, typo, stale export)
- duplicate keys in the results file (the later row would silently win)
- statuses the uploader cannot map
- FAIL rows with no defect and no comment, BLOCKED rows with no comment (evidence rule)
It also lists TE runs that the file leaves untouched, for information.

Exit codes: 0 safe to upload, 1 problems found, 2 unreadable input.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Kept in step with results-uploader.ts (fieldAliases and STATUS_MAP).
ALIASES = {
    "key": ["test_id", "testkey", "test_key", "jira_id", "jiraid", "key", "id", "tc", "testcase"],
    "status": ["status", "result", "pass_fail", "passfail", "outcome"],
    "comment": ["comment", "comments", "notes", "note", "remark", "remarks"],
    "defect": ["defect", "bug", "issue", "defect_description", "bugid", "bug_id"],
}
STATUS_MAP = {
    "PASS": "PASS", "PASSED": "PASS", "FAIL": "FAIL", "FAILED": "FAIL",
    "BLOCKED": "BLOCKED", "TODO": "TODO", "SKIP": "TODO", "SKIPPED": "TODO",
}


@dataclass
class Row:
    key: str
    status: str
    comment: str = ""
    defect: str = ""


@dataclass
class Report:
    problems: list[str] = field(default_factory=list)
    untouched: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.problems


def _norm_header(h: str) -> str:
    return re.sub(r"[^a-z0-9_]", "", h.strip().lower())


def read_results(path: Path) -> list[Row]:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        items = data.get("results", []) if isinstance(data, dict) else data
        return [
            Row(
                key=str(i.get("testKey", "")).strip(),
                status=str(i.get("status", "")).strip(),
                comment=str(i.get("comment") or ""),
                defect=str(i.get("defect") or ""),
            )
            for i in items
        ]
    reader = csv.reader(io.StringIO(text))
    rows = [r for r in reader if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise ValueError("CSV needs a header row and at least one data row")
    headers = [_norm_header(h) for h in rows[0]]
    col = {}
    for name, aliases in ALIASES.items():
        col[name] = next((headers.index(a) for a in aliases if a in headers), None)
    if col["key"] is None or col["status"] is None:
        raise ValueError("CSV needs a test key column (e.g. test_id) and a status column")

    def cell(r: list[str], name: str) -> str:
        i = col[name]
        return r[i].strip() if i is not None and i < len(r) else ""

    return [Row(cell(r, "key"), cell(r, "status"), cell(r, "comment"), cell(r, "defect")) for r in rows[1:]]


def read_te_export(path: Path) -> set[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    runs = data.get("runs") if isinstance(data, dict) else None
    if not isinstance(runs, list):
        raise ValueError("TE export must be the JSON written by `npm run status-list -- --export json`")
    return {str(r["testKey"]) for r in runs if r.get("testKey")}


def check(rows: list[Row], te_keys: set[str], *, allow_unmatched: bool = False) -> Report:
    rep = Report()
    seen: dict[str, int] = {}
    for n, r in enumerate(rows, start=2):  # row 1 is the header in CSV terms
        where = f"row {n} ({r.key or 'no key'})"
        if not r.key:
            rep.problems.append(f"{where}: missing test key")
            continue
        if r.key in seen:
            rep.problems.append(f"{where}: duplicate key, also on row {seen[r.key]}")
        seen[r.key] = n
        status = STATUS_MAP.get(re.sub(r"[^A-Za-z]", "", r.status).upper())
        if status is None:
            rep.problems.append(f"{where}: unknown status {r.status!r}")
            continue
        rep.counts[status] = rep.counts.get(status, 0) + 1
        if r.key not in te_keys and not allow_unmatched:
            rep.problems.append(f"{where}: not a test run in this TE")
        if status == "FAIL" and not (r.defect.strip() or r.comment.strip()):
            rep.problems.append(f"{where}: FAIL needs a defect or comment")
        if status == "BLOCKED" and not r.comment.strip():
            rep.problems.append(f"{where}: BLOCKED needs a comment saying what blocked it")
    rep.untouched = sorted(te_keys - set(seen))
    return rep


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("results", type=Path)
    p.add_argument("te_export", type=Path)
    p.add_argument("--allow-unmatched", action="store_true", help="report keys missing from the TE but do not fail")
    a = p.parse_args(argv)
    try:
        rows = read_results(a.results)
        te_keys = read_te_export(a.te_export)
    except (OSError, ValueError, KeyError) as exc:
        print(f"preflight: cannot read input: {exc}", file=sys.stderr)
        return 2
    rep = check(rows, te_keys, allow_unmatched=a.allow_unmatched)
    summary = ", ".join(f"{k} {v}" for k, v in sorted(rep.counts.items())) or "none"
    print(f"{len(rows)} result rows · {len(te_keys)} runs in TE · statuses: {summary}")
    if rep.untouched:
        print(f"untouched TE runs ({len(rep.untouched)}): {', '.join(rep.untouched[:20])}" + (" …" if len(rep.untouched) > 20 else ""))
    for line in rep.problems:
        print(f"PROBLEM {line}")
    print("OK: safe to run the uploader in --dry-run, then --upload" if rep.ok else f"{len(rep.problems)} problem(s): fix before uploading")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
