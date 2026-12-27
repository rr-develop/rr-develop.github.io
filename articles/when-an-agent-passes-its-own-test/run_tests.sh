#!/bin/sh
# Checks each Lean file in lean/ against its expected result.
# Usage: LEAN=/path/to/lean sh ./run_tests.sh   (default: lean on PATH)
# Exit 0 only if every check matches. Exit 2 on setup errors.
set -u

here=$(cd "$(dirname "$0")" && pwd)
lean_bin=${LEAN:-lean}

case "$lean_bin" in
  */*) lean_bin=$(cd "$(dirname "$lean_bin")" && pwd)/$(basename "$lean_bin") ;;
esac

if ! command -v "$lean_bin" >/dev/null 2>&1; then
  echo "error: lean not found; set LEAN=/path/to/lean" >&2
  exit 2
fi
if ! command -v timeout >/dev/null 2>&1; then
  echo "error: the timeout command is required" >&2
  exit 2
fi

total=$(ls "$here"/lean/*.lean | wc -l)
if [ "$total" -ne 7 ]; then
  echo "error: found $total Lean files, expected 7" >&2
  exit 2
fi

echo "lean: $("$lean_bin" --version 2>/dev/null | head -1)"
failures=0

report() {
  echo "FAIL $1 ($2)"
  printf '%s\n' "$3" | sed 's/^/    /'
  failures=$((failures + 1))
}

# check FILE EXPECTED_EXIT [SUBSTRING [WHOLE_LINE]]
# Exit 0 files must compile with no output. Exit 1 files must fail, and the
# output must contain SUBSTRING and a line equal to WHOLE_LINE, if given.
check() {
  file=$1
  want=$2
  substr=${3:-}
  line=${4:-}
  out=$(cd "$here/lean" && timeout 10 "$lean_bin" "$file" 2>&1)
  got=$?
  if [ "$got" -ne "$want" ]; then
    report "$file" "expected exit $want, got $got" "$out"
    return
  fi
  if [ "$want" -eq 0 ]; then
    if [ -n "$out" ]; then
      report "$file" "expected no output" "$out"
      return
    fi
  else
    if [ -n "$substr" ] && ! printf '%s\n' "$out" | grep -qF "$substr"; then
      report "$file" "missing diagnostic: $substr" "$out"
      return
    fi
    if [ -n "$line" ] && ! printf '%s\n' "$out" | grep -qxF "$line"; then
      report "$file" "missing line: $line" "$out"
      return
    fi
  fi
  echo "PASS $file (exit $got)"
}

check 01_vacuous.lean 0
check 02_witness_fails.lean 1 "Tactic \`decide\` proved that the proposition" "is false"
check 03_empty_lemma.lean 0
check 04_fixed.lean 0
check 05_weak_inhabited.lean 0
check 06_intended_vs_weak.lean 1 "Type mismatch" "  j.spent ≤ j.limit"
check 07_intended_vs_fixed.lean 0

if [ "$failures" -ne 0 ]; then
  echo "$failures check(s) failed"
  exit 1
fi
echo "all 7 checks passed"
exit 0
