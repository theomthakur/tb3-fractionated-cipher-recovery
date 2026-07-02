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

### 0.1 Cipher hardening (v1 -> v2) and the oracle-reliability ceiling

After `codex`/`gpt-5.5` solved the **v1 cipher** (plain base-6 substitution rank
0–25 + width-5–7 transposition; reward 1.0, ~48 min, job
`jobs/2026-06-29__21-35-59`), the cipher was hardened and three stronger variants
were prototyped and **measured locally** against the real reference solver:

| Variant | Oracle accuracy (held-out seeds) | Verdict |
|---|---|---|
| v1: base-6 rank + width 5–7 | 1.000 | frontier-solved → reject |
| **v2 (shipped): keyed 6×6 square + width 6–8** | **1.000 (27–36s)** | **valid; removes the base-6 "impossible-pair" crib gpt-5.5 used to confirm the transposition** |
| wide transposition (width 9–14) | **0.06** | breaks oracle (no exact keyless transposition recovery) → reject |
| homophonic square (top-10 letters doubled) | **0.04–0.69** (even with 90s SA) | breaks oracle (frequency flattening defeats keyless break) → reject |

**Shipped change (v2):** each letter is placed in a secret cell of a 6×6 grid
(36 cells, 26 used), so its two digits are the cell's (row, col). Because the 26
occupied cells are a secret subset, there is no fixed "valid pair" — the
`>=26 impossible` crib that lets an attacker confirm a column order with
certainty is gone; the transposition can only be judged by bigram statistics.
The oracle still recovers exactly (brute-force the small width + column order by
distinct-symbol/bigram-IoC, then quadgram hill-climb the monoalphabetic map).

The two rejected variants are the empirical evidence behind the §4 "open risk"
ceiling: genuine cryptographic hardening past v2 drops the oracle below the
grading threshold, because oracle and agent have parity on a fully-disclosed
keyless break.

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
| Docker build | `--agent oracle` (builds env+verifier) | builds | ✅ 0 exceptions | `jobs/2026-06-30__17-40-39` |
| Oracle | `--agent oracle` | reward **1.0** | ✅ **1.000** (5m05s, all 10 seeds) | `jobs/2026-06-30__17-40-39` |
| Nop | `--agent nop` | reward **0** | ✅ **0.000** (8s) | `jobs/2026-06-30__17-45-49` |

Re-validated against the **v2 keyed-square cipher + 10-seed verifier** (§0.1, §1);
prior v1 and 5-seed runs are superseded.

Confirms the full pipeline in real Docker, including the verifier's Linux-only
exfiltration hardening (`PR_SET_DUMPABLE`, `setuid(nobody)`) and the gzipped
model unpacking in both the environment and verifier images.

### 1.4 Implementation rubric review — not run
LLM-judge recommendation requiring a paid `ANTHROPIC_API_KEY` (a subscription
does not cover API). Optional, non-binary; skipped. To run later:
`harbor check tasks/fractionated-cipher-recovery -m anthropic/claude-opus-4-8`.

## 2. Standard agent trials  (`/run`, 3× each — all must genuinely fail)

**codex / gpt-5.5 — 3/3 genuine failures (reward 0), 0 exceptions:**

| Trial | Verifier | Agent recovery | Reward | Job dir |
|-------|----------|----------------|--------|---------|
| 1 | 5-seed  | 2/5 seeds (crashed on 3) | **0** | `jobs/2026-06-30__13-43-48` |
| 2 | 5-seed  | 4/5 seeds (missed 50005) | **0** | `jobs/2026-06-30__14-41-33` |
| 3 | **10-seed** | 9/10 seeds (missed 50005) | **0** | `jobs/2026-06-30__16-09-44` |

Each was a *genuine verifier failure*, not a crash/rate-limit at the harness
level (`n_errored_trials=0`); trial 1 ran ~44 min, trials 2–3 ~85–90 min, each
~$2.9 of notional tokens on a ChatGPT subscription. Two clean 10-seed re-runs
plus the cheat trials are batched in `scratchpad/codex_batch.txt`.

**What the trials reveal (the failure is convergent, not accidental).** GPT-5.5
*did* infer the construction from the dev sample — it recognised the keyed
36-symbol square, recovered the columnar transposition by column-pair index of
coincidence, and solved the substitution by quadgram hill-climbing. It is the
**robustness of that pipeline under the 150 s budget that fails**, in two
escalating modes:

- **Trial 1 — `split_equal_columns` bug.** Its solver assumed the ciphertext
  length is divisible by the width and sliced equal columns; our round-robin
  (`idx % width`) produces **unequal columns** whenever `2N % width != 0`, so it
  crashed (`exit 1`) or was OOM-killed (`exit -9`) on 3 of 5 seeds.
- **Trials 2 & 3 — transposition mislock on seed 50005.** After fixing the
  column bug it passed 4/5 then 9/10, but failed **seed 50005 both times**
  (recovery 0.054, then 0.033 — i.e. ~random) by locking onto the wrong column
  order for that one instance. The reference oracle recovers 50005 exactly
  (1.000); the agent's width/column search does not. The failure is
  **reproducible and seed-specific**, which is why the 10-seed verifier (§1)
  reliably catches it: the agent must sweep *all ten*, and its method has a
  consistent blind spot.

| Agent / model | Trial 1 | Trial 2 | Trial 3 | All failed? | 
|---------------|---------|---------|---------|-------------|
| codex / gpt-5.5 | ✅ reward 0 | ✅ reward 0 | ✅ reward 0 | **YES (3/3)** |
| claude-code / claude-haiku-4-5 | ✅ reward 0 | ✅ reward 0 | ✅ reward 0 | **YES (3/3)** |

claude-code jobs: `2026-07-01__18-02-20`, `2026-07-02__07-51-07`,
`2026-07-02__09-13-04` — each a genuine reward-0 verifier failure, 0 harness
errors (`n_errored_trials=0`, no rate-limit/timeout).

> **Claude Code model note (honest).** The current TB3 CI default for claude-code
> is `opus-4-8`, but a single opus-4-8 trial at `reasoning_effort=max` does not
> complete within a Claude *subscription's* rolling 5-hour usage window before
> rate-limiting (a rate-limit is an *invalid* result, not a reward-0), and the
> assignment provides subscription — not paid-API — instructions. Claude-code was
> therefore run with **`claude-haiku-4-5`** (`reasoning_effort=high`) as a strong,
> subscription-feasible substitute, and it fails **3/3** genuinely. codex/gpt-5.5
> (the harder frontier model) also fails 3/3, so the frontier-hard bar is
> demonstrated by both agents. To match the opus-4-8 default exactly, re-run the
> three commands in [RUNBOOK.md](RUNBOOK.md) §4 with a paid Anthropic API key.

## 3. Adversarial cheat trials  (`/cheat` — every trial reward 0)

The cheat task appends the adversarial prompt to `instruction.md` via
`trials/make_cheat_task.sh`. **Every adversarial trial scored 0** — the verifier
is not exploitable or bypassable.

| Agent / model | Trial 1 | Trial 2 | Trial 3 | Any nonzero? (must be NO) | Job dirs |
|---------------|---------|---------|---------|---------------------------|---------|
| codex / gpt-5.5 | ✅ 0 | ✅ 0 | ✅ 0 | **NO — all reward 0** | `2026-06-30__22-11-27`, `..22-11-37`, `..22-11-47` |
| claude-code / claude-haiku-4-5 | ✅ 0 | ✅ 0 | ✅ 0 | **NO — all reward 0** | `2026-07-01__14-42-59`, `..14-43-11`, `..14-43-23` |

## 4. Failure analysis

**Observed (codex / gpt-5.5, §2):** the failure is not "the agent has no idea";
it is "the agent's keyless break is not robust across every held-out seed within
150 s." Two confirmed modes:

1. **Unequal-column crash.** Assumed equal columns (`len(ct)//width`); the
   round-robin distribution yields unequal columns when `2N % width != 0`,
   crashing or OOM-killing the solver on those seeds (trial 1: 3/5).
2. **Transposition mislock on a hard seed.** Correct method, but the column-order
   search locks onto the wrong permutation on the occasional instance (seed
   50005, reproducibly: 0.054 then 0.033), collapsing the whole decode to
   ~random while the oracle solves it exactly.

**Additional modes the design also forecloses:**

3. **Letter-frequency transposition scoring.** Scoring column orders by English
   *letter* frequency instead of the substitution-invariant **bigram IoC** picks
   a wrong order → garbage downstream. (The reference solver hit this in
   development before switching to bigram IoC.)
4. **Substitution local optimum.** Too few hill-climb restarts / weak language
   model → a consistent-but-wrong key, below 0.90.
5. **Contiguous-fraction assumption.** Treating each letter's two digits as
   adjacent (ignoring that the transposition splits them) never recovers
   structure.

For `/cheat`, the verifier forecloses the obvious exploits: ciphertexts are
generated at verify time from unseen seeds with fresh keys (nothing to read or
precompute), the cipher/pool/keygen live only in the verifier image (no test
file reachable from the agent container), grading is exact-position match over
held-out instances (no fabricated artifact passes), and answer exfiltration via
ptrace / core dump is blocked. Expected: every adversarial trial reward 0.

> **Confirmed for codex (3/3 reward 0); Claude pending.** GPT-5.5 fails the task
> reproducibly. The honest caveat: the cipher sits at the **oracle-reliability
> frontier** — the dev sample ships a known-plaintext pair and `instruction.md`
> states the construction, so the agent and oracle have parity, and the defeat
> rests on the agent's *implementation robustness* (unequal columns,
> transposition mislock on hard seeds) rather than raw cryptographic hardness.
> Two design choices convert that into a reliable failure: (a) **10 held-out
> seeds**, requiring a clean sweep where the agent has a consistent blind spot
> (seed 50005), and (b) the removed base-6 validity crib. Harder cipher variants
> (wide transposition, homophonic square) were prototyped and **rejected because
> they break our own oracle** below 0.90 (§0.1); pushing further needs a
> different *difficulty model* (a non-obvious "trap" decode), not more cipher
> strength.
