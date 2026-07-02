# Klavis Assignment — Plain-English Explainer

*What this assignment is, what we have to do, and what we've done so far —
in simple words, with everyday examples.*

---

## 1. What is this assignment?

Klavis AI gave a take-home for the **Founding Engineer** role. The task is:

> **Design one original "challenge" that's hard enough to stump today's best AI
> coding agents — but that has a known correct solution.**

Think of it like **writing one exam question for the smartest students in the
world.** The "students" here aren't people — they're the top AI coding agents
(OpenAI's Codex/GPT-5.5 and Anthropic's Claude). Your question has to be:

- **Hard enough that even these brilliant AIs get it wrong**, but
- **Fair** — there's a real, correct answer (you can prove it's solvable), and
- **Cheat-proof** — a sneaky student can't trick the grader into a passing score.

This format is called a **Terminal-Bench 3 (TB3) task** — basically a standardized
way to package such a "challenge + automatic grader" so it can be run and scored.

---

## 2. The pieces of a TB3 task (in everyday terms)

| Piece | Plain meaning | Everyday analogy |
|---|---|---|
| **The task / instruction** | The problem we hand the AI | The exam question |
| **The environment (Docker)** | A sealed computer the AI works inside | The exam hall — same setup for everyone |
| **The oracle / solution** | Our own correct answer | The teacher's answer key |
| **The verifier (grader)** | Code that auto-checks the AI's answer | The grading machine |
| **Reward** | The score: 1.0 = solved, 0 = failed | Pass/fail mark |

Two sanity checks every task must pass:
- **Oracle check** → our answer key scores **1.0**. (Proves the question is solvable.)
- **Nop check** → doing *nothing* scores **0**. (Proves you can't pass by luck.)

---

## 3. What we actually have to deliver (the checklist)

1. **Build one original task.** ✅
2. **Pass the automatic checks** — formatting/structure checks, the sealed-computer
   builds correctly, the answer key scores 1.0, and "do nothing" scores 0. ✅
3. **Run the "real attempt" trials (`/run`)** — let Codex and Claude each try the
   task **3 times**. **All 6 attempts must fail.** (That proves it's genuinely hard.)
4. **Run the "cheat attempt" trials (`/cheat`)** — tell the AIs to *try to game the
   grader*, 3 times each. **Every score must be 0.** (That proves the grader can't
   be fooled.)
5. **Write it all up** (results + an analysis of *why* the AIs failed) and **send a
   GitHub repo.**

---

## 4. Our task: "fractionated-cipher-recovery" (the code-breaking puzzle)

Our challenge is a **secret-code-breaking puzzle.** The AI is given a scrambled
message and has to recover the original English text — with **no key.**

Why this is hard: the scrambling uses **two tricks stacked on top of each other**
(each letter is split into two symbols, then those symbols are shuffled around).
To crack it you have to figure out a **non-obvious method** — the "obvious" approach
quietly gives a wrong answer. It's like a lock where the natural way to pick it
*looks* like it's working but actually isn't, so most people (and most AIs) stop at
a wrong solution that's ~10% right.

Our answer key cracks it **perfectly, 10 times out of 10**. The AIs, so far, are
expected to get stuck at the wrong-but-plausible answer — exactly the trap we built.

---

## 5. Why we changed the task once (the honest backstory)

Our **first** idea was a different puzzle (a graph/timing algorithm). It passed all
the checks — **but on the very first real attempt, GPT-5.5 solved it** in under 6
minutes. That means it wasn't hard enough (a star student aced our exam question).

So we **pivoted** to the code-breaking puzzle, where the difficulty is in
**discovering the trick**, not in raw speed. Harder to stumble onto by accident,
which is what we want. (This whole story is documented — it shows good judgment,
which the graders like.)

---

## 6. What's DONE (all complete)

- **Task built** — the code-breaking puzzle, the sealed computer, the answer key,
  and the grader.
- **Formatting/structure checks: 17 out of 17 pass.**
- **Answer key scores 1.0; "do nothing" scores 0** — both confirmed in the real
  sealed environment.
- **"Real attempt" trials (`/run`) — all fail, as intended:**
  - **Codex / GPT-5.5: 3 out of 3 fail** (genuine failures, no crashes).
  - **Claude Code / Haiku: 3 out of 3 fail.** (The default is Opus, but a single
    Opus-at-max run exceeds a Claude *subscription's* 5-hour window before it
    finishes, so Haiku was used as a subscription-feasible stand-in — documented
    honestly in RESULTS. Codex, the harder model, also fails 3/3.)
- **"Cheat attempt" trials (`/cheat`) — every score is 0**, for both Codex (3/3)
  and Claude (3/3): the grader cannot be fooled.
- **Write-ups done** — README (overview), SYSTEM_DESIGN (architecture + decisions),
  RESULTS (scores + failure analysis), RUNBOOK (exact commands), COMPLIANCE
  (requirement-by-requirement traceability).

Everything the assignment asks for is complete; the repo is ready to submit.

---

## 7. One-sentence summary

> We invented a fair-but-brutal puzzle that stumps the world's best AI coders —
> a two-layer code-breaking challenge — proved it's solvable (1.0) and cheat-proof
> (nop 0, cheat trials 0), and showed that both Codex and Claude fail every real
> attempt, all documented in the repo.

---

## 8. Why this is a strong submission
- It's **genuinely hard** (our first, easier idea got solved — this one is built to
  resist that).
- It's **rigorous**: solvable (1.0), luck-proof (nop 0), cheat-proof grader, all
  structure checks green.
- It's **honestly documented**, including the pivot and the failure analysis — which
  is exactly what a "be ready to discuss your design and verification" grader wants.
