---
name: results-upload
description: Turn a results file (CSV/JSON/Markdown from Comet, Maestro, CI or manual testing) into a safe Xray status update — normalise, preflight-check against the live TE, dry-run, and upload only after the user approves. Use whenever results need to go into a Test Execution.
---

# results-upload

Replaces the "status update", "Jira/Xray API" and "evidence governance" skills listed in
the old CLAUDE.md.

## Inputs
- A results file the uploader can parse (see `projects/jira/testExecutioner/CLAUDE.md`).
- `TE`: the target Test Execution key.
- Optional: an evidence folder of screenshots named by test key.

## Steps
1. **Export the TE** (read-only): `npm run status-list -- --te <TE> --export json --out /tmp/te.json`
   (run in `projects/jira/testExecutioner`).
2. **Preflight** (no network):
   `python preflight/check_results.py <results-file> /tmp/te.json`
   - Exit 1: show every `PROBLEM` line and stop. Typical fixes: wrong TE, typo in a key,
     duplicate rows, a FAIL with no defect note, a BLOCKED with no reason.
   - Use `--allow-unmatched` only when the user says the extra keys are expected.
3. **Dry run**: `npm run dry-run -- --file <results-file> --te <TE> [--evidence <dir>]`.
   Check the evidence count: every FAIL and BLOCKED should have at least one file.
4. **Ask for approval.** Show the counts per status and the keys that will change.
   Uploading changes shared test records; it needs an explicit "yes" for this TE.
5. **Upload**: `npm run upload -- --file <results-file> --te <TE> [--evidence <dir>]`.
6. **Verify**: export the TE again and confirm each uploaded key shows the new status.
   Report any key that did not change.

## Output
```
TE <key>: uploaded n (PASS a · FAIL b · BLOCKED c · TODO d), skipped m, verified n/n
Evidence attached: x files · Missing evidence: <keys or none>
```

## Boundaries
- Never upload without steps 2–4. Never retry a failed upload in a loop.
- Never invent results: a test with no result stays TODO.
- Credentials come from `.env` only. Never print them or put them in files or comments.
