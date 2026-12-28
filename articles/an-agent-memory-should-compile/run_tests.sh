#!/bin/sh
# Builds two versions of one Lean module to .olean in a temporary directory,
# then checks a consumer file against each, and checks that the consumer fails
# without an import. Exit 0 only if every check matches. Exit 2 on setup errors.
# Usage: LEAN=/path/to/lean sh ./run_tests.sh   (default: lean on PATH)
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
if [ "$(ls "$here"/src/ChecksLib.lean "$here"/src/weak/ChecksLib.lean "$here"/consumer/*.lean 2>/dev/null | wc -l)" -ne 4 ]; then
  echo "error: expected 4 Lean source files in src/ and consumer/" >&2
  exit 2
fi

work=$(mktemp -d "${TMPDIR:-/tmp}/checks.XXXXXX") || exit 2
trap 'rm -rf "$work"' EXIT INT TERM
mkdir -p "$work/good" "$work/weak"

echo "lean: $("$lean_bin" --version 2>/dev/null | head -1)"
failures=0

report() {
  echo "FAIL $1 ($2)"
  printf '%s\n' "$3" | sed 's/^/    /'
  failures=$((failures + 1))
}

# run_check NAME EXPECTED_EXIT LEAN_PATH_DIR SOURCE [SUBSTRING [WHOLE_LINE [ERROR_COUNT]]]
# Exit 0 requires no output unless WHOLE_LINE is given. Exit 1 requires the
# diagnostic substring and/or whole line, and ERROR_COUNT lines with "error:".
run_check() {
  name=$1; want=$2; lp=$3; src=$4
  substr=${5:-}; line=${6:-}; errs=${7:-}
  out=$(cd "$work" && LEAN_PATH="$lp" timeout 10 "$lean_bin" "$src" 2>&1)
  got=$?
  if [ "$got" -ne "$want" ]; then
    report "$name" "expected exit $want, got $got" "$out"
    return
  fi
  if [ -n "$line" ]; then
    if ! printf '%s\n' "$out" | grep -qxF "$line"; then
      report "$name" "missing line: $line" "$out"
      return
    fi
  elif [ "$want" -eq 0 ] && [ -n "$out" ]; then
    report "$name" "expected no output" "$out"
    return
  fi
  if [ -n "$substr" ] && ! printf '%s\n' "$out" | grep -qF "$substr"; then
    report "$name" "missing diagnostic: $substr" "$out"
    return
  fi
  if [ -n "$errs" ]; then
    n=$(printf '%s\n' "$out" | grep -c "error:")
    if [ "$n" -ne "$errs" ]; then
      report "$name" "expected $errs error(s), got $n" "$out"
      return
    fi
  fi
  echo "PASS $name (exit $got)"
}

# Build both versions of the module. Each must compile with no output.
build() {
  src=$1; dest=$2; name=$3
  cp "$src" "$dest/ChecksLib.lean"
  out=$(cd "$dest" && timeout 10 "$lean_bin" -o ChecksLib.olean ChecksLib.lean 2>&1)
  got=$?
  if [ "$got" -ne 0 ] || [ -n "$out" ]; then
    report "$name" "expected a clean build, got exit $got" "$out"
    return
  fi
  echo "PASS $name (exit $got)"
}

build "$here/src/ChecksLib.lean" "$work/good" build_good_module
build "$here/src/weak/ChecksLib.lean" "$work/weak" build_weak_module

# Consumer with the good module: compiles, and its axiom set is the expected one.
run_check consumer_good_module 0 "$work/good" "$here/consumer/two_jobs.lean" \
  "" "'two_jobs' depends on axioms: [propext, Quot.sound]"

# Consumer without an import: must fail on the missing declaration.
run_check consumer_without_import 1 "$work/good" "$here/consumer/two_jobs_noimport.lean" \
  "Invalid field notation" "" 1

# Same consumer against the weakened module: must fail in omega.
run_check consumer_weakened_module 1 "$work/weak" "$here/consumer/two_jobs.lean" \
  "omega could not prove the goal" "" 2

if [ "$failures" -ne 0 ]; then
  echo "$failures check(s) failed"
  exit 1
fi
echo "all 5 checks passed"
exit 0
