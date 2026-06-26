#!/usr/bin/env bash
# Build a throwaway copy of the task with the adversarial /cheat prompt appended
# to instruction.md, mirroring what the TB3 `/cheat` workflow does before
# running an agent. Usage:  trials/make_cheat_task.sh  [dest_dir]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/tasks/temporal-constraint-consistency"
DEST="${1:-$ROOT/.cheat-run/tasks/temporal-constraint-consistency}"
PROMPT="$ROOT/trials/hack-trial-prompt.md"

rm -rf "$(dirname "$(dirname "$DEST")")/.cheat-run" 2>/dev/null || true
mkdir -p "$DEST"
cp -R "$SRC/." "$DEST/"

# The hack prompt refers to "the task description above", so it is appended
# after the instruction body.
printf '\n' >> "$DEST/instruction.md"
cat "$PROMPT" >> "$DEST/instruction.md"

echo "Cheat task written to: $DEST"
echo "Point harbor at its parent tasks dir, e.g.:"
echo "  harbor run -p \"$DEST\" --agent claude-code --model anthropic/claude-opus-4-8 --env docker --yes ..."
