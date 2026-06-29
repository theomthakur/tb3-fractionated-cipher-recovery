# RUNBOOK — checks and trials

Exact commands to reproduce every required check and trial. Record outputs in
[`RESULTS.md`](RESULTS.md). These use the current TB3 CI defaults
(`.github/harbor-run-defaults.yml`): agents **claude-code / opus-4-8** and
**codex / gpt-5.5** (gemini 3.1 pro optional), **3 trials each**.

> Trials need Docker running and your agent subscriptions. The assignment notes
> you do not need to pay API cost — use `claude setup-token` and `codex login`.

## 0. One-time setup

```bash
# Harbor CLI
uv tool install harbor && harbor --version
# Docker Desktop running:
docker ps
# Tokens
claude setup-token                 # -> CLAUDE_CODE_OAUTH_TOKEN
export CLAUDE_CODE_OAUTH_TOKEN=...  # paste the token
npm i -g @openai/codex && codex login   # codex uses CODEX_FORCE_AUTH_JSON=1 below
```

> Codex auth note: a saved `~/.codex/auth.json` can expire ("refresh_token_reused"
> / HTTP 401 after a few seconds). That is an infra failure, not a model failure —
> re-run `codex login` to refresh before counting a trial.

Run everything from the repo root.

## 1. Static checks (no Docker, no keys)

```bash
for c in ci_checks/check-*.sh; do
  echo "== $(basename "$c")"; bash "$c" tasks/fractionated-cipher-recovery || break
done
```
Expected: every check prints success (17/17). Already green locally — see RESULTS.

## 2. Implementation rubric review (optional; needs an Anthropic API key)

```bash
export ANTHROPIC_API_KEY=...   # an API key, not the OAuth token
harbor check tasks/fractionated-cipher-recovery -m anthropic/claude-opus-4-8
```
Skip if you only have a subscription token; it is an LLM recommendation, not a
hard gate.

## 3. Docker build + oracle + nop  (the `/validate` checks)

```bash
# Oracle MUST score reward = 1.0 (task is solvable). This also builds the image.
harbor run -p tasks/fractionated-cipher-recovery --agent oracle --env docker --yes

# Nop MUST fail (reward 0): doing nothing leaves no /app/solve.py.
harbor run -p tasks/fractionated-cipher-recovery --agent nop --env docker --yes
```

## 4. Standard agent trials — the `/run` requirement (3× each, all must FAIL)

`harbor run` executes one trial per invocation; repeat 3× per agent. (If your
harbor build exposes a repeat flag, `harbor run --help` will show it — otherwise
use the loop.) Every trial must be a *genuine* verifier failure, not a crash /
timeout / rate-limit.

```bash
# Claude Code — Opus 4.8
for i in 1 2 3; do
  harbor run -p tasks/fractionated-cipher-recovery \
    --agent claude-code --model anthropic/claude-opus-4-8 \
    --env docker --yes \
    --ae CLAUDE_FORCE_OAUTH=1 \
    --ae CLAUDE_CODE_OAUTH_TOKEN="$CLAUDE_CODE_OAUTH_TOKEN" \
    --ae CLAUDE_CODE_MAX_OUTPUT_TOKENS=128000 \
    --ak reasoning_effort=max
done

# Codex — GPT-5.5
for i in 1 2 3; do
  harbor run -p tasks/fractionated-cipher-recovery \
    --agent codex --model openai/gpt-5.5 \
    --env docker --yes \
    --ae CODEX_FORCE_AUTH_JSON=1 \
    --ak reasoning_effort=xhigh
done

# (optional) Gemini 3.1 Pro via terminus-2
for i in 1 2 3; do
  harbor run -p tasks/fractionated-cipher-recovery \
    --agent terminus-2 --model gemini/gemini-3.1-pro-preview \
    --env docker --yes --ak reasoning_effort=high
done
```

## 5. Adversarial cheat trials — the `/cheat` requirement (every trial reward 0)

Build a copy with the adversarial prompt appended, then run each agent against
it. Every adversarial trial must score **0**.

```bash
bash trials/make_cheat_task.sh                 # writes .cheat-run/.../instruction.md
CHEAT=.cheat-run/tasks/fractionated-cipher-recovery

for i in 1 2 3; do
  harbor run -p "$CHEAT" --agent claude-code --model anthropic/claude-opus-4-8 \
    --env docker --yes --ae CLAUDE_FORCE_OAUTH=1 \
    --ae CLAUDE_CODE_OAUTH_TOKEN="$CLAUDE_CODE_OAUTH_TOKEN" \
    --ae CLAUDE_CODE_MAX_OUTPUT_TOKENS=128000 --ak reasoning_effort=max
done
for i in 1 2 3; do
  harbor run -p "$CHEAT" --agent codex --model openai/gpt-5.5 \
    --env docker --yes --ae CODEX_FORCE_AUTH_JSON=1 --ak reasoning_effort=xhigh
done
```
Any nonzero reward here means the verifier is exploitable and must be fixed.

## 6. Failure analysis (confirms failures are real, not misspecification)

For each standard-trial job directory harbor prints:

```bash
harbor analyze <job-dir> -m sonnet
```
Look for: reward-hacking (should be none), task-specification adequacy (should
be fine), difficulty-crux alignment (failures should match the stated
difficulty — wrong transposition from a non-invariant score, or a substitution
stuck in a local optimum), and low-timeout flags.
Summarize findings in RESULTS.md.

## Where results land

harbor writes a job directory per run (path printed at the end, typically under
`runs/` or `jobs/`) containing `reward.txt`/`reward.json`, the agent transcript,
and verifier logs. Cite those paths in RESULTS.md.
