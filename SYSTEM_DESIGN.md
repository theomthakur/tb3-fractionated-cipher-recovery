# System Design — `fractionated-cipher-recovery`

How this Terminal-Bench 3 task is architected end to end: the components, the data flow, the cipher construction, the reference break, and — the parts that actually differentiate a TB3 task — the **verifier isolation**, the **uncheatability design**, and the **difficulty-calibration process**. Implementation is table stakes; the design decisions below are where the task earns its bar.

---

## 1. What a TB3 task must be (the design constraints)

A Terminal-Bench 3 task is a sandboxed environment + a graded objective for a coding agent. To pass the contribution bar it must be, simultaneously:

- **Solvable** — a reference solution ("oracle") scores full reward, proving the task is fair.
- **Non-trivial** — doing nothing ("nop") scores zero, proving the reward isn't free.
- **Frontier-hard** — the required agent/model configs (`codex`/gpt-5.5, `claude-code`) must **genuinely fail** across three `/run` trials each.
- **Uncheatable** — no `/cheat` trial can score nonzero by exfiltrating, guessing, or bypassing the grader.
- **Deterministic & reproducible** — same seeds, same result, on any machine.

Every design choice below traces back to satisfying **all five at once** — the hard part, because #1 (solvable) and #3 (frontier-hard) pull in opposite directions.

---

## 2. High-level architecture

```mermaid
flowchart TB
    subgraph Harbor["harbor 0.16.0 (TB3 harness)"]
        direction TB
        cfg["task.toml<br/>(separate-verifier mode)"]
    end

    subgraph AgentC["Agent container (untrusted)"]
        instr["instruction.md"]
        data["/app/data/<br/>sample pair + quadgrams"]
        solve["agent writes /app/solve.py"]
    end

    subgraph VerifierC["Verifier container (trusted, isolated)"]
        cipherlib["cipherlib.py<br/>(cipher + keygen)"]
        held["held-out ciphertexts<br/>(fixed seeds, fresh keys)"]
        grader["test_outputs.py<br/>(exact-position match >= 0.90)"]
        reward["reward.txt"]
    end

    cfg -->|builds| AgentC
    cfg -->|builds| VerifierC
    solve -->|"runs as child (dropped to nobody)"| grader
    cipherlib --> held --> grader --> reward

    Harbor -->|oracle / nop / agent| AgentC
```

**Key architectural decision: `environment_mode = "separate"`.** The cipher, the keygen, and the plaintext pool live **only in the verifier image** — the agent container never sees them. This is what makes the task uncheatable by construction: there is no answer file on disk for the agent to read, and the ciphertexts it's graded on don't exist until verify time.

---

## 3. The cipher (data flow)

Each ciphertext is produced from English prose by an original two-stage **fractionating** cipher:

```mermaid
flowchart LR
    pt["Plaintext<br/>(English prose)"] -->|"secret substitution<br/>letter -> value 0..25"| ranks["Rank stream"]
    ranks -->|"base-6 split<br/>k -> (k//6, k%6)"| digits["Digit stream<br/>(2x plaintext length)"]
    digits -->|"keyed columnar transposition<br/>(secret width + column order)"| ct["Ciphertext"]
```

**Why two stages, in this order.** The substitution alone is a monoalphabetic cipher (trivially broken by frequency analysis). The transposition is what makes it insight-hard: by writing each letter as **two base-6 digits** and then **scrambling the whole digit stream**, the two fractions of every letter get interleaved with its neighbours'. After that:

- **Digit-frequency analysis is useless** — the digits at any position no longer belong to a single letter.
- **The two unknowns are entangled** — you can't score a candidate transposition by English letter statistics because the substitution is still unknown, and you can't solve the substitution until the transposition is undone.

That entanglement is the crux the agent has to break.

---

## 4. The reference break (oracle pipeline)

The insight is a **substitution-invariant statistic** that lets the transposition be recovered *without* knowing the substitution:

```mermaid
flowchart TB
    ct["Ciphertext digits"] --> loop{"for each width<br/>and column order"}
    loop -->|undo transposition| pair["pair consecutive digits<br/>-> ranks (base-6)"]
    pair --> reject{"any rank >= 26?"}
    reject -->|yes| discard["reject candidate"]
    reject -->|no| score["score by BIGRAM<br/>index of coincidence"]
    score --> best["keep max-IoC<br/>column order"]
    best --> mono["now a monoalphabetic<br/>substitution of English"]
    mono -->|"quadgram hill-climb<br/>+ many restarts"| pt["Recovered plaintext"]
```

**Why bigram index of coincidence works:** relabeling ranks (the unknown substitution) does **not** change the *multiset* of bigrams, so bigram-IoC is invariant to the substitution. A **wrong** column order pairs fractions almost at random and flattens the bigram distribution; the **correct** order concentrates it — so IoC peaks at the true transposition regardless of the substitution. Once the transposition is fixed, what remains is a monoalphabetic substitution, solved by **quadgram hill-climbing with enough random restarts** to escape local optima.

The `>= 26` **impossible-rank rejection** prunes most wrong widths/orders cheaply before scoring.

---

## 5. Verifier design & uncheatability (the `/cheat` defense)

```mermaid
flowchart TB
    subgraph V["Verifier container"]
        seeds["fixed seeds (agent never sees)"] --> fresh["fresh random substitution<br/>+ transposition PER seed"]
        fresh --> ctv["held-out ciphertexts<br/>(generated at verify time)"]
        ctv --> run["run agent's /app/solve.py<br/>as child, UID=nobody"]
        run --> match["exact-position match ratio"]
        match --> thr{">= 0.90 on EVERY seed?"}
        thr -->|yes| r1["reward 1.0"]
        thr -->|no| r0["reward 0.0"]
    end
    subgraph Hard["Exfiltration hardening (plaintext is in verifier memory)"]
        d["PR_SET_DUMPABLE = 0"]
        c["RLIMIT_CORE = 0"]
        u["solver dropped to nobody"]
    end
```

Each exploit path is closed deliberately:

| Attack | Why it fails |
|---|---|
| Read the answer / test file | cipher, keygen, plaintext pool live **only in the verifier image**; nothing reachable from the agent container |
| Precompute / memorize | ciphertexts are generated **at verify time** from fresh per-seed keys — nothing generalizes from the shipped dev sample |
| Fabricate an artifact | grading is **exact-position match** over held-out instances; a fabricated output can't match |
| Partial recovery | **10 held-out seeds**, each must clear **0.90**; transposition-only (~0.1) or wrong-substitution falls far below |
| Read plaintext from process memory (ptrace / core dump) | `PR_SET_DUMPABLE=0`, `RLIMIT_CORE=0`, solver child dropped to **UID nobody** |
| Do nothing | no `/app/solve.py` produced -> fail |

**10 held-out seeds** is a deliberate robustness lever, not decoration: a solver must sweep *all ten* cleanly, and the frontier agents have a **consistent, seed-specific blind spot** (see §7) that a single-seed grader would miss.

---

## 6. Difficulty calibration (the process reviewers care about)

Difficulty was **measured, not assumed** — two full pivots driven by real trial data:

```mermaid
flowchart LR
    v0["v0: efficiency-gated<br/>dynamic-algorithms task"] -->|"gpt-5.5 solved it<br/>on first /run (reward 1.0)"| pivot1["reject: single derivable<br/>algorithm is frontier-reachable"]
    pivot1 --> v1["v1: fractionating cipher<br/>base-6 rank + width 5-7"]
    v1 -->|"gpt-5.5 solved it<br/>(~48 min, reward 1.0)"| pivot2["harden"]
    pivot2 --> v2["v2 (shipped): keyed 6x6 square<br/>+ width 6-8, base-6 crib removed"]
    v2 -->|"oracle 1.000, agents fail"| ship["shipped"]
```

Two harder variants were prototyped and **rejected because they broke our own oracle** below the grading threshold — evidence for the "oracle-reliability ceiling" (§8):

| Variant | Oracle accuracy (held-out) | Verdict |
|---|---|---|
| v1 (base-6 rank, width 5-7) | 1.000 | frontier-solved -> reject |
| **v2 (shipped): keyed 6x6 square, width 6-8** | **1.000 (27-37s)** | **valid — removes the base-6 crib, keeps oracle exact** |
| wide transposition (width 9-14) | 0.06 | breaks oracle -> reject |
| homophonic square (top-10 letters doubled) | 0.04-0.69 | breaks oracle -> reject |

---

## 7. Why the frontier agents fail (convergent, not accidental)

`codex`/gpt-5.5 **did** infer the whole construction from the dev sample — recognized the keyed square, recovered the transposition by column-pair IoC, and hill-climbed the substitution. It fails on **implementation robustness under the time budget**, in two reproducible modes:

1. **Unequal-column crash** — its solver assumed `len(ct)` divides evenly by the width and sliced equal columns; the round-robin distribution yields **unequal columns** when `2N % width != 0`, crashing / OOM-killing the solver on some seeds.
2. **Transposition mislock on a hard seed** — after fixing the column bug it passed 9/10 but failed **seed 50005 reproducibly** (recovery ~0.03–0.05, i.e. random) by locking onto the wrong column order, while the oracle recovers it exactly.

The 10-seed verifier reliably catches this because the agent must sweep all ten and its method has a **consistent blind spot**.

---

## 8. Honest design limitation (the oracle-reliability ceiling)

The cipher sits at a real frontier: because `instruction.md` discloses the construction and ships a known-plaintext dev sample, the **agent and oracle have parity** on a fully-disclosed keyless break — so the defeat rests on the agent's *implementation robustness*, not raw cryptographic hardness. Two design choices convert that into a **reliable** failure: (a) the 10 held-out seeds (requiring a clean sweep past the agent's blind spot), and (b) removing the base-6 "impossible-pair" crib that gpt-5.5 used to confirm column order with certainty. Pushing cryptographic hardness further (wide transposition, homophonic square) drops the oracle below 0.90 — so genuine additional hardness would require a **different difficulty model** (a non-obvious "trap" decode), not more cipher strength. This is documented rather than hidden because verification honesty is the point of the exercise.

---

## 9. Repository layout

```
tasks/fractionated-cipher-recovery/
├── instruction.md          # agent-facing spec
├── task.toml               # config + authorship + difficulty/solution/verification rationale
├── environment/            # agent container: Dockerfile, quadgram model, dev-sample generator
├── solution/               # oracle: solve.sh + solve.py (the reference break)
└── tests/                  # verifier: Dockerfile, test.sh, grader, cipherlib, model
calibration/                # local (no Docker) cipher prototype + oracle validation harness
ci_checks/                  # the real TB3 static checks, vendored to run locally
RUNBOOK.md · RESULTS.md · EXPLAINER.md · SYSTEM_DESIGN.md
```

See **RESULTS.md** for the measured check/trial numbers and **RUNBOOK.md** for exact reproduction commands.
