"""Tests for the results preflight check. Synthetic keys from the fictional TE-10001..TE-10118 range."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_results as cr  # noqa: E402

SAMPLES = Path(__file__).resolve().parents[2] / "samples"


def _te(tmp_path: Path, keys: list[str]) -> Path:
    p = tmp_path / "te.json"
    p.write_text(json.dumps({"te": "TE-10082", "total": len(keys), "runs": [
        {"runId": f"r{i}", "testKey": k, "summary": "s", "status": "TODO"} for i, k in enumerate(keys)
    ]}))
    return p


def test_bundled_samples_parse_in_both_formats() -> None:
    csv_rows = cr.read_results(SAMPLES / "sample-results.csv")
    json_rows = cr.read_results(SAMPLES / "sample-results.json")
    assert csv_rows[0].key == "TE-10083" and csv_rows[0].status == "PASS"
    assert json_rows[2].defect.startswith("Offer code")


def test_clean_file_passes(tmp_path: Path) -> None:
    rows = [cr.Row("TE-10083", "PASS"), cr.Row("TE-10084", "failed", defect="BUG"), cr.Row("TE-10085", "BLOCKED", comment="store closed")]
    rep = cr.check(rows, {"TE-10083", "TE-10084", "TE-10085", "TE-10086"})
    assert rep.ok
    assert rep.counts == {"PASS": 1, "FAIL": 1, "BLOCKED": 1}
    assert rep.untouched == ["TE-10086"]


def test_every_problem_kind_is_reported() -> None:
    rows = [
        cr.Row("TE-10083", "PASS"),
        cr.Row("TE-10083", "PASS"),          # duplicate
        cr.Row("TE-10999", "PASS"),          # not in TE
        cr.Row("TE-10084", "MAYBE"),         # unknown status
        cr.Row("TE-10085", "FAIL"),          # no defect/comment
        cr.Row("TE-10086", "BLOCKED"),       # no comment
        cr.Row("", "PASS"),                  # missing key
    ]
    text = "\n".join(cr.check(rows, {"TE-10083", "TE-10084", "TE-10085", "TE-10086"}).problems)
    for fragment in ("duplicate key", "not a test run", "unknown status", "FAIL needs", "BLOCKED needs", "missing test key"):
        assert fragment in text


def test_allow_unmatched_downgrades_only_that_check() -> None:
    rep = cr.check([cr.Row("TE-10999", "PASS")], {"TE-10083"}, allow_unmatched=True)
    assert rep.ok


def test_cli_exit_codes(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    te = _te(tmp_path, ["TE-10083", "TE-10084", "TE-10085", "TE-10086", "TE-10087"])
    assert cr.main([str(SAMPLES / "sample-results.csv"), str(te)]) == 0
    assert "OK" in capsys.readouterr().out
    wrong_te = _te(tmp_path, ["TE-10001"])
    assert cr.main([str(SAMPLES / "sample-results.csv"), str(wrong_te)]) == 1
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    assert cr.main([str(SAMPLES / "sample-results.csv"), str(bad)]) == 2
