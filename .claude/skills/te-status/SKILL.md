---
name: te-status
description: Read a Test Execution's current state before doing anything else with it — scope, what is truly pending, prior batches — and propose what to run next. Read-only. Use at the start of any Xray/TE task, when asked "what's left in TE-…", or to resume an interrupted run.
---

# te-status

Replaces the "context loading", "execution triage" and "recovery" skills listed in the
old CLAUDE.md. It only reads; it never changes Xray.

## Inputs
- `TE`: a Test Execution key in the fictional range `TE-10001..TE-10118` (never a real key).
- Optional: a folder of earlier batch files or result files to compare against.

## Steps
1. Export the live state (read-only API call):
   `cd projects/jira/testExecutioner && npm run status-list -- --te <TE> --export json`
   If credentials are missing, stop and say so. Do not guess statuses from old files.
2. Group runs by status: `TODO`, `EXECUTING`, `BLOCKED`, `FAILED`, `PASSED`, other.
   "Truly pending" = `TODO` + `EXECUTING` + `BLOCKED` whose blocker may have cleared.
   `FAILED` is not pending unless a fix has shipped; say which.
3. If earlier batch or result files exist, list pending keys that already have a result
   in a file but not in Xray. These are upload gaps, not reruns.
4. Rank reruns: blocked tests whose blocker is gone first, then `TODO` by priority
   (labels or summary), then failures with a fix.

## Output (fixed format, so it can be diffed between sessions)
```
TE <key> · <n> runs · exported <date>
PASSED a · FAILED b · BLOCKED c · EXECUTING d · TODO e
Upload gaps (result exists, Xray not updated): <keys or none>
Proposed next batch (max 10): <key> — <reason>
```

## Boundaries
- Read-only. Never call `reset`, `upload` or `single-update` from this skill.
- Act only on keys present in the export.
- No real issue keys, hostnames or account data in the output.
