# Compliance Matrix — assignment requirements → status → evidence

Maps every requirement in [ASSIGNMENT.md](ASSIGNMENT.md) (and the Terminal-Bench 3 CI it points to) to its status and where the evidence lives. Kept deliberately honest — limitations are marked, not hidden.

Legend: DONE = met & recorded · PARTIAL = met with a documented constraint · TODO = still to run.

## Automated checks
| Requirement | Status | Evidence |
|---|---|---|
| Required static checks | **DONE** — 17/17 pass | `ci_checks/*.sh`; RESULTS §1.1 |
| Implementation-rubric check | **PARTIAL** — skipped (needs a paid `ANTHROPIC_API_KEY`; non-binary LLM-judge recommendation) | RESULTS §1.4; RUNBOOK §2 |
| Docker build | **DONE** | RESULTS §1.3 (job `2026-06-30__17-40-39`) |
| Oracle validation (solvable) | **DONE** — reward **1.0**, 10/10 held-out seeds exact | RESULTS §1.2–1.3; `calibration/validate_cipher.py` |
| Nop validation (non-trivial) | **DONE** — reward **0.0** | RESULTS §1.3 (job `2026-06-30__17-45-49`) |

## Standard agent trials (`/run`) — 3× each config, all must genuinely fail
| Config | Status | Evidence |
|---|---|---|
| **codex / gpt-5.5** (CI default) | **DONE** — 3/3 genuine reward-0 failures, 0 harness errors | RESULTS §2 (jobs `..13-43-48`, `..14-41-33`, `..16-09-44`) |
| **claude-code / opus-4-8** (CI default) | **PARTIAL / constraint** — opus-4-8 at reasoning_effort=max does not complete within a Claude *subscription's* rolling window (rate-limit = infra failure, doesn't count). Ran **claude-code / haiku-4-5** as a subscription-feasible substitute: **3/3 genuine reward-0 failures, 0 harness errors** (`2026-07-01__18-02-20`, `2026-07-02__07-51-07`, `2026-07-02__09-13-04`). | RESULTS §2 + note |
| gemini 3.1 pro (optional) | **N/A** — optional per CI | — |

> **Honest note on the claude-code config:** the CI default model is `opus-4-8`. The assignment explicitly provides *subscription* instructions, and a single opus-4-8/max trial exceeds the subscription's 5-hour window before completing — so a valid (non-rate-limited) opus trial isn't reproducible on a subscription. Options to fully close this: (a) run 3× opus-4-8 via a **paid Anthropic API key** (~$10–40/trial), or (b) accept the documented Haiku evidence + the fully-compliant **codex 3/3** as the frontier-hard proof. Decide before submitting; whichever, keep this note.

## Adversarial trials (`/cheat`) — every trial reward 0
| Config | Status | Evidence |
|---|---|---|
| codex / gpt-5.5 | **DONE** — 3/3 reward **0.0**, 0 harness errors | jobs `2026-06-30__22-11-27`, `..22-11-37`, `..22-11-47` (task `.cheat-run/tasks/fractionated-cipher-recovery`) |
| claude-code / haiku-4-5 (substitute) | **DONE** — 3/3 reward **0.0**, 0 harness errors | jobs `2026-07-01__14-42-59`, `..14-43-11`, `..14-43-23` |

> The cheat task appends the adversarial prompt via `trials/make_cheat_task.sh`; every trial scored 0, confirming the verifier is not exploitable/bypassable.

## Documentation deliverables
| Requirement | Status | Evidence |
|---|---|---|
| GitHub repo with the task | **DONE** (push before submitting) | whole repo |
| Document commands + configs | **DONE** | RUNBOOK.md |
| Document check + trial results | **DONE** (update as remaining trials complete) | RESULTS.md |
| Brief failure analysis | **DONE** | RESULTS §4; SYSTEM_DESIGN §7 |
| Task design / verification / iteration write-up | **DONE** | README.md, SYSTEM_DESIGN.md, RESULTS §0 |
| Authorship metadata accurate | **VERIFY** — `author_name`, `author_email`, `relevant_experience` in `task.toml` | task.toml `[metadata]` |

## To finalize before submitting (checklist)
- [x] claude-code `/run` = 3/3 clean (haiku-4-5; jobs `18-02-20`, `07-51-07`, `09-13-04`).
- [x] `/cheat` trials complete — codex 3/3 + claude-code 3/3, all reward 0.
- [x] RESULTS §2 + §3 updated with final numbers and the honest opus/haiku note.
- [ ] (Optional) Run 3× opus-4-8 via a paid Anthropic API key to match the CI default exactly.
- [ ] Confirm `task.toml` authorship + `relevant_experience` are accurate.
- [ ] Remove `EMAIL_DRAFT.md` from the public repo; it's a personal draft.
- [ ] `git status` clean; gitignore keeps `jobs/`, `.cheat-run/`, logs, `__pycache__`, `.claude/` out.
