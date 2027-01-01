#!/bin/bash
# Runs the automated test groups side by side. Usage: game/tests/run.sh [group ...]
cd "$(dirname "$0")/.." || exit 1
groups=("$@"); [ $# -eq 0 ] && groups=("units moves guns rules" tdm dom snd ffa gun zombies net)
out=$(mktemp -d); pids=()
for i in "${!groups[@]}"; do
	timeout 150 godot --headless --path . res://tests/run.tscn -- ${groups[$i]} > "$out/$i" 2>&1 & pids+=($!)
done
bad=0
for i in "${!pids[@]}"; do wait "${pids[$i]}" || bad=1; done
cat "$out"/* | grep -vE "^$|^Godot Engine|ObjectDB instances|at: cleanup"
rm -r "$out"
exit $bad
