# Improvements

Last scan: 2026-12-07 · Source: review of a 13-tool "personal AI ecosystem" prompt
against this repo. Process: `.claude/skills/improvement-scan/SKILL.md`.

## Next up
| # | Improvement | Verdict | Effort | Evidence |
|---|---|---|---|---|
| 1 | Turn the "Must-Have Agent Skills" list into real skills | Adopt | M | `CLAUDE.md` lists 10 skills; `.claude/skills/` did not exist before this scan |
| 2 | Slim the root `CLAUDE.md`; move Comet and Xray rules into the project folders | Adopt | S | Root is 106 lines; `testCaseFullMeal/` and `testExecutioner/` already have their own `CLAUDE.md` |
| 3 | Grade generated test cases and Comet prompts with AERE | Prototype | M | `testCaseFullMeal/src/generators/comet-prompt-generator.ts` has no quality check on its output |
| 4 | Inject Jira/Xray credentials from a secrets manager instead of `.env` | Later | M | `CLAUDE.md` "Environment": `.env required for Jira/Xray credentials` |

## Details

### 1. Real skills from the skills list
- **Problem** (verified): the root `CLAUDE.md` describes skills such as execution
  triage, status update and evidence governance. They are loaded as prose into
  every session, whatever the task.
- **Proposal**: one `.claude/skills/<name>/SKILL.md` per skill, starting with the
  two most used: execution triage and status update. Each has inputs, steps and an
  output contract. `CLAUDE.md` keeps a one-line pointer.
- **How we'll know**: the root `CLAUDE.md` gets shorter, and a triage task loads
  only the triage skill.

### 2. Scoped context (the useful idea from ICM Architect)
- **Problem** (verified): the root file mixes repo-wide rules (sanitization) with
  tool-specific ones (Comet prompt wording, Xray issue-type IDs).
- **Proposal**: keep sanitization, structure and commands at the root. Move Comet
  rules to `projects/jira/testCaseFullMeal/CLAUDE.md` and Xray IDs to the shared
  client's folder. Do not install ICM Architect; take its principle only.

### 3. Evaluate the generators
- **Proposal**: export ~20 generated test cases as an AERE dataset. Grade them with
  deterministic checks (required fields, one offer per order, explicit
  PASS/FAIL/BLOCKED criteria) before any LLM judge.
- **How we'll know**: an AERE gate runs in CI on the generator's sample output.

## Considered and rejected
| Idea | Why not |
|---|---|
| n8n for Jira/Xray sync | `testExecutioner` and the shared client already do it in code, with tests and CI. n8n adds a service to run and a source-available licence |
| Self-hosted Bitwarden/Vaultwarden | A security-critical service to maintain. If #4 happens, use a hosted secrets manager CLI |
| openai/mcpfs for super-appium | Developer demo, read-only. super-appium already talks MCP directly (`mcp.config.json`) |

## Done
| Item | Commit |
|---|---|
