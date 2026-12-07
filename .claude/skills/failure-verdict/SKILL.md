---
name: failure-verdict
description: Decide FAIL vs BLOCKED (vs flaky/rerun) for a failed test from its evidence, using the shared failure-triage labels, and write a defect-ready note. Use for any non-passing test before its result is recorded, and always for targeted offers that were not visible.
---

# failure-verdict

Replaces the "targeted-offer handling" skill and applies the shared failure-triage
labels (the same seven labels AERE evaluates in
`ai-evaluation-framework/examples/failure-triage/`).

## Inputs
- The failed step, the error text, any screenshot or network evidence, retry outcome,
  and the environment health at the time.

## Decide the triage label first
| Label | Evidence that decides it | Xray status |
|---|---|---|
| `product_defect` | The product behaved wrongly and it reproduces | **FAIL** + defect note |
| `blocked` | A business precondition stopped the test: store closed, OTP, consent, account locked, offer not eligible or not visible for this account/daypart/date | **BLOCKED** + reason |
| `test_data` | Data missing, consumed or expired (gift card balance, deleted user, expired coupon) | **BLOCKED** + "test data:" reason |
| `environment` | A shared test-environment service was down or misconfigured | **BLOCKED** + "environment:" reason |
| `infrastructure` | Browser/device/runner failed | leave **TODO**, rerun |
| `flaky` | Passed on retry or alternating history, timing-shaped error | **PASS** only if the rerun passed; note "flaky" |
| `unknown` | Not enough evidence | leave **TODO**; say what evidence is missing |

Rules carried over from CLAUDE.md:
- A targeted offer that is not visible is **BLOCKED**, never FAIL, unless there is
  evidence the account was eligible at that time.
- One offer per order unless the test says otherwise; a second offer in the cart makes
  the order invalid evidence, not a product failure.
- Prefer `unknown` over a guess. A wrong FAIL costs more trust than a TODO.

## Output (one block per test)
```
<test key> · <label> → <Xray status> · confidence low|medium|high
Evidence: <the specific line, screenshot or response that decided it>
Note: <for FAIL: expected vs actual, order/confirmation number, discount amounts>
```
Optionally also write the record in the failure-record schema (v1.0) so it can join
the AERE triage dataset. Records must stay synthetic or sanitised: no hosts, keys,
real store data or customer details.

## Boundaries
- This skill decides and writes notes. Recording the status is `results-upload`'s job.
