# Terminal-Bench 3 task: `temporal-constraint-consistency`

An original [Terminal-Bench 3](https://github.com/harbor-framework/terminal-bench-3)
task built to the current TB3 contribution + CI bar. The agent must implement an
**efficient offline solver for fully-dynamic 2-colorability** of an
add/retract/query constraint log, and the verifier is built so that only a
correct *and* efficient solution passes — while adversarial attempts score zero.

> **Note on authorship metadata.** `task.toml` sets `author_name`,
> `author_email`, and a `relevant_experience` paragraph. Confirm these are
> accurate for you and edit before submitting — reviewers calibrate the
> difficulty/solution claims against the stated experience.

## The task in one paragraph

A log records pairwise `SAME` / `DIFF` constraints between entities. Each
constraint is **added** and later **retracted**, so the set in force changes
over time. At each `Q` event the solver must report whether the currently
active constraints are mutually satisfiable (the entities can be 2-colored with
no violated constraint). Deliverable: `/app/solve.py`, stdlib-only, answering
logs of up to ~200k events within 30 s per run. See
[`tasks/temporal-constraint-consistency/instruction.md`](tasks/temporal-constraint-consistency/instruction.md).

## Why it meets the TB3 bar

- **Beyond the frontier (genuine difficulty, not arbitrary).** Retraction kills
  every incremental union-find approach. The two shortcuts an agent reaches for
  — per-query rebuild, and incremental-DSU-with-rebuild-on-retract — both exceed
  the time budget by ~100× on the graded instances (the instances are tuned to
  keep the active set large *and* retractions frequent). The only solution that
  fits is offline: segment-tree-over-event-time + **parity union-find with
  rollback** and a live contradiction counter. Getting parity, rollback, and
  interval decomposition all correct at once — so a `DIFF`-induced odd cycle
  reports `NO` exactly while active and flips back to `YES` the instant it is
  retracted — is where strong models reliably break.
- **Cleanly solvable.** A correct, fast oracle is provided
  ([`solution/solve.py`](tasks/temporal-constraint-consistency/solution/solve.py));
  it answers 200k-event logs in <1 s.
- **Robust, uncheatable verifier.** Separate verifier container; held-out
  instances generated at verify time from seeds the agent never sees; small
  seeds graded against an *obviously-correct brute force* (which also
  cross-checks the fast reference at runtime); large seeds gated by a hard time
  cap; exact-match grading on every answer; and answer-exfiltration hardening
  (`PR_SET_DUMPABLE=0`, `RLIMIT_CORE=0`, solver dropped to `nobody`). Doing
  nothing fails; guessing fails; "fast but wrong" and "right but slow" both fail.
- **Realistic.** Auditing equality/inequality constraint logs over time appears
  in entity resolution, type/unification checking, configuration management, and
  access-policy conflict detection.

## Repository layout

```
tasks/temporal-constraint-consistency/
├── instruction.md                 # agent-facing task spec
├── task.toml                      # config + metadata (separate verifier mode)
├── environment/
│   ├── Dockerfile                 # agent container; stages a dev sample
│   └── gen_sample.py              # builds /app/data/sample_{events,expected}.txt
├── solution/
│   ├── solve.sh                   # oracle: installs solve.py as the artifact
│   └── solve.py                   # reference (efficient) solution
└── tests/
    ├── Dockerfile                 # verifier image (pytest pinned, bakes /tests)
    ├── test.sh                    # verifier entry point -> reward.txt
    ├── test_outputs.py            # grading + hardening + seed configs
    ├── taskgen.py                 # held-out instance generator
    ├── bruteforce.py              # obviously-correct slow ground truth
    └── reference.py               # efficient offline reference

calibration/                       # local difficulty proof (no Docker/agents)
├── validate.py                    # brute == reference == oracle, + timing gap
├── medium_solve.py                # the rebuild-on-retract shortcut (still too slow)
ci_checks/                         # the real TB3 static checks (vendored to run locally)
RUNBOOK.md                         # exact commands for checks + /run + /cheat trials
RESULTS.md                         # check + trial results and failure analysis
```

## Status of validation

| Requirement | How verified here | Result |
|---|---|---|
| Static checks (17) | real TB3 `ci_checks/*.sh` run locally | **17/17 pass** |
| Algorithm correctness | brute == reference == oracle over 405 seeds + adversarial cases | **all agree** |
| Solvable (oracle) | oracle exact-matches ground truth on every seed config, <1 s | **pass (logic)** |
| Non-trivial (nop) | no `/app/solve.py` ⇒ verifier fails | **fails as required** |
| Efficiency gate | naive & rebuild-on-retract exceed 30 s cap by ~100× | **both time out** |
| Docker build / oracle / nop via harbor | requires Docker + harbor | **run via RUNBOOK** |
| `/run` agent trials (3× each) | requires Docker + harbor + tokens | **run via RUNBOOK → RESULTS** |
| `/cheat` adversarial trials | requires Docker + harbor + tokens | **run via RUNBOOK → RESULTS** |

Items marked *logic* were validated with the actual task code under host Python;
the Docker-backed `harbor` runs and the live agent/cheat trials are executed by
the maintainer following [`RUNBOOK.md`](RUNBOOK.md), with outputs recorded in
[`RESULTS.md`](RESULTS.md).

## Reproduce the local validation

```bash
python3 calibration/validate.py                       # correctness + timing gap
for c in ci_checks/check-*.sh; do bash "$c" tasks/temporal-constraint-consistency; done
```

## License

MIT — see [LICENSE](LICENSE). This work is the author's own; published
independently.
