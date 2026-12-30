#!/usr/bin/env bash
# Runs every test group side by side. BLENDER and GODOT may name the programs.
cd "$(dirname "$0")"; out=$(mktemp -d); code=0; pids=()
B=${BLENDER:-$(ls -d "/c/Program Files/Blender Foundation"/*/blender.exe 2>/dev/null | sort -V | tail -1)}
groups=${*:-people world rigging game rigged live}
for g in $groups; do "$B" -b --factory-startup --python-exit-code 1 --python test_toolkit.py -- "$g" >"$out/$g" 2>&1 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || code=1; done
for g in $groups; do grep -E "^(PASS|FAIL|GODOT)" "$out/$g" || echo "FAIL $g"; grep -q "^PASS" "$out/$g" || tail -15 "$out/$g"; done
exit $code
