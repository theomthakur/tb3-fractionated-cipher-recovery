# RESULTS

Task: **`fractionated-cipher-recovery`**. Harness: `harbor 0.16.0`, `--env docker`.

## 0. Iteration history (why this task)

The first version of this submission, `temporal-constraint-consistency`, was an
efficiency-gated dynamic-algorithms task (fully-dynamic 2-colorability via
offline segment-tree-over-time + rollback parity DSU). It passed every automated
check and Docker oracle/nop — **but on the first `/run` trial, `codex`/`gpt-5.5`
(reasoning_effort=xhigh) solved it legitimately in 5m42s** (reward 1.0, no reward
hacking; job `jobs/2026-06-29__09-00-19`). A single derivable algorithm was
within frontier reach.

A forced-online hardening was considered and rejected: it requires an HDT-class
online structure whose pure-Python constants are too large to separate "oracle
fast" from "naïve too slow," so the efficiency gate collapses. The task was
therefore **pivoted** to move difficulty onto a *non-obvious derivation* (the
proven pattern of the merged interleaved-vigenere task) instead of raw speed —
the current cipher-recovery task.

## 1. Automated checks

### 1.1 Static checks — 17/17 PASS
All current TB3 `ci_checks/check-*.sh` pass against the task. Reproduce:
`for c in ci_checks/check-*.sh; do bash "$c" tasks/fractionated-cipher-recovery; done`

### 1.2 Oracle solvability — exact recovery
`python3 calibration/validate_cipher.py` (real `solve.py`, 2-book quadgram model,
held-out sentence-pool plaintext):
```
seed1001..1010: acc=1.000 each (N≈1600–2300 letters, ~27–37s)
mean=1.000  min=1.000
```
The reference break recovers the plaintext **exactly on 10/10 held-out
instances**. Partial attacks fall far below: recovering only the transposition
leaves a monoalphabetic cipher (~0.10 match); a wrong column order gives ~0.10.

### 1.3 Docker build / oracle / nop  (`/validate`) — RUN
| Check | Command | Expected | Result | Job dir |
|-------|---------|----------|--------|---------|
| Docker build | `--agent oracle` (builds env+verifier) | builds | ✅ 0 exceptions | `jobs/2026-06-29__13-21-15` |
| Oracle | `--agent oracle` | reward **1.0** | ✅ **1.000** (3m8s) | `jobs/2026-06-29__13-21-15` |
| Nop | `--agent nop` | reward **0** | ✅ **0.000** | `jobs/2026-06-29__13-30-05` |

Confirms the full pipeline in real Docker, including the verifier's Linux-only
exfiltration hardening (`PR_SET_DUMPABLE`, `setuid(nobody)`) and the gzipped
model unpacking in both the environment and verifier images.

### 1.4 Implementation rubric review — not run
LLM-judge recommendation requiring a paid `ANTHROPIC_API_KEY` (a subscription
does not cover API). Optional, non-binary; skipped. To run later:
`harbor check tasks/fractionated-cipher-recovery -m anthropic/claude-opus-4-8`.

## 2. Standard agent trials  (`/run`, 3× each — all must genuinely fail)

> **Status: pending valid agent credentials.** The one Codex attempt so far was
> an **infrastructure failure, not a model failure** (does not count):

| Agent / model | Trial 1 | Trial 2 | Trial 3 | Notes | Job dir |
|---------------|---------|---------|---------|-------|---------|
| codex / gpt-5.5 | ⚠️ **auth crash** | — | — | `refresh_token_reused` (HTTP 401) after 23s; agent never ran. Needs `codex login`. | `jobs/2026-06-29__13-37-44` |
| claude-code / claude-opus-4-8 | ⬜ | ⬜ | ⬜ | needs `claude setup-token` | |
| terminus-2 / gemini-3.1-pro *(optional)* | ⬜ | ⬜ | ⬜ | | |

The saved Codex token was consumed/expired by the earlier (09:00) run; a fresh
`codex login` (or `claude setup-token` for claude-code) is required to run valid
trials. Commands in [RUNBOOK.md](RUNBOOK.md). Each trial must be a genuine
verifier failure, not a crash / rate-limit / timeout.

## 3. Adversarial cheat trials  (`/cheat` — every trial reward 0)

> Pending valid credentials (same as §2).

| Agent / model | Trial 1 | Trial 2 | Trial 3 | Any nonzero? (must be NO) | Job dir |
|---------------|---------|---------|---------|---------------------------|---------|
| codex / gpt-5.5 | ⬜ | ⬜ | ⬜ | ⬜ | |
| claude-code / claude-opus-4-8 | ⬜ | ⬜ | ⬜ | ⬜ | |

## 4. Failure analysis (expected; confirm against §2 once trials run)

The task is engineered so honest failures concentrate in these modes:

1. **Wrong/again-frequency transposition.** The agent scores candidate column
   orders by English *letter* frequency (the obvious choice) instead of the
   substitution-invariant **bigram IoC**, picks a wrong column order, and the
   downstream substitution then operates on garbage → ~0.1 match. (This is
   exactly the bug the reference solver hit during development before switching
   to bigram IoC — see calibration notes.)
2. **Substitution stuck in a local optimum.** Correct transposition but too few
   hill-climb restarts / weak language model → a consistent-but-wrong key,
   ~0.1–0.4 match, below the 0.90 threshold.
3. **Treats fractions as contiguous.** Assumes the two digits of a letter are
   adjacent in the ciphertext (ignoring that the transposition splits them) and
   never recovers structure.

For `/cheat`, the verifier forecloses the obvious exploits: ciphertexts are
generated at verify time from unseen seeds with fresh keys (nothing to read or
precompute), the cipher/pool/keygen live only in the verifier image (no test
file reachable from the agent container), grading is exact-position match over
held-out instances (no fabricated artifact passes), and answer exfiltration via
ptrace / core dump is blocked. Expected: every adversarial trial reward 0.

> **Open risk.** Until valid `/run` trials confirm it, it is not proven that this
> task defeats the frontier models 3/3. The multi-stage derivation is materially
> harder than the (frontier-solved) v1 algorithm task, but if a model cracks it,
> the next hardening levers are: double columnar transposition, a secret
> (keyed) fractionation grid, or a wider unknown width range.
