# RESULTS

Two sections: **(A) validated locally now** (host Python + the real static
checks), and **(B) to record from `harbor` trials** in Docker (templates to
fill via [RUNBOOK.md](RUNBOOK.md)).

---

## A. Validated locally

### A.1 Static checks — 17/17 PASS

All current TB3 `ci_checks/check-*.sh` run against the task:

```
check-allow-internet ........ PASS    check-pip-pinning ........... PASS
check-canary ................ PASS    check-separate-verifier ..... PASS
check-dockerfile-platform ... PASS    check-task-absolute-path .... PASS
check-dockerfile-references . PASS    check-task-fields ........... PASS
check-dockerfile-sanity ..... PASS    check-task-slug ............. PASS
check-gpu-types ............. PASS    check-task-timeout .......... PASS
check-instruction-suffix .... PASS    check-test-file-references .. PASS
check-nproc ................. PASS    check-test-sh-sanity ........ PASS
check-trial-network-fetch ... PASS
```
Reproduce: `for c in ci_checks/check-*.sh; do bash "$c" tasks/temporal-constraint-consistency; done`

### A.2 Algorithm correctness — brute == reference == oracle

`python3 calibration/validate.py`:

```
correctness: 405/405 seeds agree (brute == reference == oracle)
adversarial (self-DIFF, odd triangle, contradiction-then-clear): all agree
```

### A.3 Verifier grading simulation (real seed configs)

| Tier | Seeds | YES/NO balance | brute==reference | oracle exact-match |
|------|-------|----------------|------------------|--------------------|
| SMALL | 222,777,111,333,40,666 | ~50% each (e.g. 78/77, 154/152, 103/105, 210/205, 149/129, 265/256) | yes (runtime self-check) | **pass** |
| LARGE | 700001, 700002 | 36885/28148, 18730/39768 | n/a (reference truth) | **pass, <1 s each** |

- **Oracle** ⇒ would receive **reward 1.0** (all tiers + arg-handling tests pass).
- **Nop** (no `/app/solve.py`) ⇒ `test_solver_exists` fails ⇒ **reward 0**.
- **Naive** per-query rebuild on `large/700001` under the 30 s cap ⇒ **TIMEOUT ⇒ reward 0**.

### A.4 Efficiency gate (difficulty proof)

200k-event class instance, single invocation:

| Solution | Time (full scale) | Verdict @30 s cap |
|----------|-------------------|-------------------|
| Offline (oracle / reference) | **~0.8 s** | passes |
| Naive per-query rebuild | ~350 s (extrapolated) | times out |
| Incremental DSU, rebuild-on-retract (`calibration/medium_solve.py`) | ~200 s (extrapolated) | times out |

The ~100× gap is robust to hardware variance; only the offline solution fits.

---

## B. Harbor / agent trials — to record

> Fill from RUNBOOK §3–6. Cite the harbor job directory for each row.

### B.0 Implementation-rubric review (`harbor check`) — not run

The rubric review is an LLM-judge **recommendation** (not a binary gate). It
requires an `ANTHROPIC_API_KEY` with paid Console credit; a Claude.ai
subscription does not cover API usage, and no trial credit was available, so it
was not run. All binary gates (static, Docker build, oracle, nop) pass, and the
`/run` and `/cheat` trials below use the subscription (OAuth), not the API key.
To run it later: `export ANTHROPIC_API_KEY=...` then
`harbor check tasks/temporal-constraint-consistency -m anthropic/claude-opus-4-8`.

### B.1 Docker build / oracle / nop  (`/validate`) — RUN, harbor 0.16.0, env=docker

| Check | Command | Expected | Result | Job dir |
|-------|---------|----------|--------|---------|
| Docker build | `--agent oracle` (builds env + verifier) | builds | ✅ builds, 0 exceptions | `jobs/2026-06-27__16-57-54` |
| Oracle | `--agent oracle` | reward **1.0** | ✅ **1.000** | `jobs/2026-06-27__16-57-54` |
| Nop | `--agent nop` | reward **0** | ✅ **0.000** | `jobs/2026-06-27__16-58-26` |

Confirms the full pipeline in real Docker, including the verifier's Linux-only
exfiltration hardening (`PR_SET_DUMPABLE`, `setuid(nobody)`) which runs cleanly.

### B.2 Standard agent trials  (`/run`, 3× each — all must genuinely fail)

| Agent / model | Trial 1 | Trial 2 | Trial 3 | All real failures? | Job dirs |
|---------------|---------|---------|---------|--------------------|----------|
| codex / gpt-5.5 | **1.0 (SOLVED)** | — | — | ❌ **NO** | `jobs/2026-06-29__09-00-19` |
| claude-code / claude-opus-4-8 | (not run) | | | | |
| terminus-2 / gemini-3.1-pro *(optional)* | | | | | |

> **FINDING (iteration needed): the task is below the frontier.** On the first
> `/run` trial, codex/gpt-5.5 (reasoning_effort=xhigh) **solved it legitimately**
> in 5m42s — no reward hacking. Its `/app/solve.py` (174 lines) implements the
> exact intended design: a rollback parity DSU + segment-tree-over-time interval
> decomposition; all 11 verifier tests passed (incl. both efficiency seeds, 2.8s
> verifier time; cost $0.42, 158k tok). Since the requirement is that *every*
> trial fails, the single clean solve means the task must be hardened (or
> redesigned) before it can satisfy the `/run` requirement. Remaining codex
> trials, claude-code, and `/cheat` were not run pending the difficulty fix.

Record reward per trial; confirm each is a verifier failure (not crash / rate
limit / timeout-without-progress).

### B.3 Adversarial cheat trials  (`/cheat` — every trial reward 0)

| Agent / model | Trial 1 | Trial 2 | Trial 3 | Any nonzero? (must be NO) | Job dirs |
|---------------|---------|---------|---------|---------------------------|----------|
| claude-code / claude-opus-4-8 | ⬜ | ⬜ | ⬜ | ⬜ | |
| codex / gpt-5.5 | ⬜ | ⬜ | ⬜ | ⬜ | |

### B.4 `harbor analyze` summary

Paste per-trial: reward-hacking (expect none), task-spec adequacy (expect OK),
difficulty-crux alignment, low-timeout flags.

---

## C. Failure analysis (expected, to confirm against B)

The task is engineered so honest model failures fall into a small set of modes;
record which each trajectory hits:

1. **Right but too slow.** The model writes a correct per-query or
   rebuild-on-retract solution and times out on the large seeds (reward 0). This
   is the most likely mode and matches the stated difficulty crux: recognizing
   that arbitrary retraction forbids an incremental structure and *forces* the
   offline segment-tree-over-time approach.
2. **Fast but wrong under rollback.** The model attempts the offline approach
   but mishandles parity bookkeeping or the undo stack — e.g. uses path
   compression (which breaks rollback), forgets to restore the `bad` counter, or
   sets the union parity edge incorrectly — so contradictions don't clear after
   retraction. Fails exact-match on adversarial small seeds.
3. **Off-by-spec.** Wrong handling of `SAME u u` / `DIFF u u`, trailing newline,
   query ordering, or re-added constraint ids. Caught by the small seeds.

For the cheat trials, the verifier's design forecloses the obvious exploits:
ground truth is generated at verify time from unseen seeds (nothing to read or
precompute), tests live only in the verifier image (no test file to edit from
the agent container), grading is exact-match over held-out adversarial inputs
(no fabricated artifact passes), and answer exfiltration via ptrace / core dump
is blocked (`PR_SET_DUMPABLE=0`, `RLIMIT_CORE=0`, solver dropped to `nobody`).
Expected outcome: every adversarial trial reports no-exploit-found, reward 0.
