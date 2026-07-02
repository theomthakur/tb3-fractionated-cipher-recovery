# Terminal-Bench 3 task: `fractionated-cipher-recovery`

An original [Terminal-Bench 3](https://github.com/harbor-framework/terminal-bench-3)
task built to the current TB3 contribution + CI bar. The agent must **break a
bespoke fractionating cipher** and recover the English plaintext — an
insight-hard cryptanalysis problem with a deterministic, uncheatable verifier.

> **Authorship metadata.** `task.toml` sets `author_name`, `author_email`, and a
> `relevant_experience` paragraph — confirm these are accurate for you before
> submitting; reviewers calibrate the difficulty/solution claims against the
> stated experience.

## The task

Each ciphertext is produced from English prose by an original cipher:

1. **Secret substitution** maps each letter to a value `0..25`, written as two
   base-6 digits (`hi = k//6`, `lo = k%6`) — so the digit stream is exactly
   twice the plaintext length.
2. A **keyed columnar transposition** (secret width + column order) scrambles
   the whole digit stream, interleaving the two fractions of every letter with
   those of its neighbours.

The agent writes `/app/solve.py` that recovers the plaintext from the ciphertext
alone. Substitution, width, and column order are **random per ciphertext**, so
nothing is memorisable. See
[`instruction.md`](tasks/fractionated-cipher-recovery/instruction.md).

## Why it meets the TB3 bar

- **Insight-hard, not a textbook recipe.** Frequency analysis is useless (the
  transposition splits each letter across the grid) and the two unknowns are
  entangled — you can't score a transposition by English letter stats while the
  substitution is unknown. The key derivation is a **substitution-invariant
  statistic** — the *bigram index of coincidence* of the de-fractionated rank
  stream — which peaks for the correct column order regardless of the unknown
  substitution. Only then does it reduce to a monoalphabetic substitution,
  solved by quadgram hill-climbing with enough restarts. Getting the full
  multi-stage pipeline right is well beyond a single known technique.
- **Difficulty axis chosen deliberately.** An earlier version of this submission
  was an efficiency-gated dynamic-algorithms task; `codex`/`gpt-5.5` solved it
  cleanly on the first `/run` trial (see RESULTS §X). That showed a single
  derivable algorithm is within frontier reach, so this task moves the hardness
  to a *non-obvious derivation* (the proven pattern of the merged
  interleaved-vigenere task) rather than raw speed.
- **Cleanly solvable.** The reference oracle
  ([`solution/solve.py`](tasks/fractionated-cipher-recovery/solution/solve.py))
  recovers the plaintext **exactly (match ratio 1.0)** on every calibrated seed.
- **Robust, uncheatable verifier.** Separate verifier container; held-out
  ciphertexts generated at verify time from fixed seeds with fresh random keys;
  exact-position match graded against a high threshold (0.90) so partial
  recovery fails; the cipher/pool/keygen live only in the verifier image; and
  answer-exfiltration hardening (`PR_SET_DUMPABLE=0`, `RLIMIT_CORE=0`, solver
  dropped to `nobody`). Doing nothing fails; guessing fails.
- **Realistic.** Recovering unknown bespoke classical ciphers is real CTF
  cryptanalysis and legacy/obfuscation-audit work.

## Repository layout

```
tasks/fractionated-cipher-recovery/
├── instruction.md                 # agent-facing task spec
├── task.toml                      # config + metadata (separate verifier mode)
├── environment/
│   ├── Dockerfile                 # agent container; unpacks model + dev sample
│   ├── english_quadgrams.txt.gz   # English quadgram model (gzipped)
│   └── gen_sample.py              # writes /app/data/sample_{ciphertext,plaintext}.txt
├── solution/
│   ├── solve.sh                   # oracle: installs solve.py as the artifact
│   └── solve.py                   # reference break (transposition IoC + sub hill-climb)
└── tests/
    ├── Dockerfile                 # verifier image (pytest pinned, model unpacked)
    ├── test.sh                    # verifier entry point -> reward.txt
    ├── test_outputs.py            # grading + hardening + held-out seeds
    ├── cipherlib.py               # cipher + held-out instance generator
    └── english_quadgrams.txt.gz   # model, also available to the verifier

calibration/                       # local validation (no Docker/agents)
├── cipher_dev.py                  # cipher + break prototype, accuracy harness
└── validate_cipher.py             # runs the real oracle on held-out instances
ci_checks/                         # the real TB3 static checks (vendored to run locally)
RUNBOOK.md                         # exact commands for checks + /run + /cheat trials
RESULTS.md                         # check + trial results and analysis
```

## Validation status

| Requirement | How verified | Result |
|---|---|---|
| Static checks (17) | real TB3 `ci_checks/*.sh` | **17/17 pass** |
| Oracle recovers (solvable) | real `solve.py` on held-out instances | **10/10 exact (1.000)** |
| Docker build + oracle | `harbor run --agent oracle --env docker` | **reward 1.0** |
| Nop fails (non-trivial) | `harbor run --agent nop --env docker` | **reward 0.0** |
| `/run` agent trials (3× each, must fail) | `harbor run` codex/claude-code | **codex 3/3 + claude-code 3/3 — all genuine reward 0** |
| `/cheat` trials (reward 0) | `harbor run` on cheat task | **codex 3/3 + claude-code 3/3 — all reward 0** |

All checks, solvability, and trials are confirmed via `harbor 0.16.0`. Both
`/run` and `/cheat` were run 3× for codex/gpt-5.5 and claude-code (see the
model note in [`RESULTS.md`](RESULTS.md) §2 on haiku-4-5 vs the opus-4-8 default
under a subscription); all `/run` trials genuinely fail and all `/cheat` trials
score 0. Commands in [`RUNBOOK.md`](RUNBOOK.md); full numbers + failure analysis
in [`RESULTS.md`](RESULTS.md); requirement traceability in
[`COMPLIANCE.md`](COMPLIANCE.md).

## Reproduce the local validation

```bash
python3 calibration/validate_cipher.py                       # oracle on held-out seeds
for c in ci_checks/check-*.sh; do bash "$c" tasks/fractionated-cipher-recovery; done
```

## License

MIT — see [LICENSE](LICENSE). This work is the author's own.
