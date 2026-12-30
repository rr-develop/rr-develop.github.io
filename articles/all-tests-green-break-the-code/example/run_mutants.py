"""Apply one deliberate fault at a time to shipping.py and report which suite notices it.

Each mutant is written to a temporary directory together with one suite, and that
suite is run there with the standard unittest runner. The original shipping.py and
the test files are never modified. Run from this directory:

    python3 run_mutants.py

A mutant counts as KILLED only when the suite ran the expected number of tests (4 for
the baseline, 10 for the improved suite), unittest ends with FAILED, and every failure
or error line names one of the suite's own test methods, matching the counts in the
status line. Anything else is reported as HARNESS (the run itself went wrong, including
timeouts, import problems and an unexpected exit code) or INVALID (the mutated module
does not compile). The script exits with status 2 if any such row appears.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "shipping.py")
SUITES = {"baseline": "test_baseline.py", "improved": "test_improved.py"}
EXPECTED_RAN = {"baseline": 4, "improved": 10}

# Each mutant replaces one exact fragment, which must occur exactly once in the source.
MUTANTS = [
    {
        "id": "M1",
        "desc": "zero weight accepted: '<= 0' becomes '< 0'",
        "old": "if weight_kg <= 0:",
        "new": "if weight_kg < 0:",
    },
    {
        "id": "M2",
        "desc": "light/middle boundary at 1 kg: '<= 1' becomes '< 1'",
        "old": "if weight_kg <= 1:",
        "new": "if weight_kg < 1:",
    },
    {
        "id": "M3",
        "desc": "middle/heavy boundary at 5 kg: '<= 5' becomes '< 5'",
        "old": "elif weight_kg <= 5:",
        "new": "elif weight_kg < 5:",
        "equivalent": True,
        "why": "under the contract (ordinary finite int or float weight, bool express, the fee's "
               "numeric value and exceptions are observed), only weight 5 reaches a different "
               "branch, and there 900 + 200 * (5 - 5) equals 900. A type-sensitive test "
               "can tell them apart: 5.0 gives float 900.0 here and int 900 in the middle band",
    },
    {
        "id": "M4",
        "desc": "heavy rate changed: 200 per kg becomes 100 per kg",
        "old": "fee = 900 + 200 * (weight_kg - 5)",
        "new": "fee = 900 + 100 * (weight_kg - 5)",
    },
    {
        "id": "M5",
        "desc": "express surcharge changed: 1500 becomes 1000",
        "old": "fee += 1500",
        "new": "fee += 1000",
    },
    {
        "id": "M6",
        "desc": "express condition inverted",
        "old": "if express:",
        "new": "if not express:",
    },
    {
        "id": "M7",
        "desc": "light fee changed: 500 becomes 400",
        "old": "fee = 500",
        "new": "fee = 400",
    },
    {
        "id": "M8",
        "desc": "middle fee changed: 900 becomes 950",
        "old": "fee = 900\n",
        "new": "fee = 950\n",
    },
    {
        "id": "M9",
        "desc": "every invalid weight (zero or negative) returns 0 instead of raising",
        "old": 'raise ValueError("weight must be positive")',
        "new": "return 0",
    },
    {
        "id": "M10",
        "desc": "light/middle boundary moved: '<= 1' becomes '<= 2'",
        "old": "if weight_kg <= 1:",
        "new": "if weight_kg <= 2:",
    },
    {
        "id": "M11",
        "desc": "middle/heavy boundary moved: '<= 5' becomes '<= 6'",
        "old": "elif weight_kg <= 5:",
        "new": "elif weight_kg <= 6:",
    },
]

FAILURE_LINE = re.compile(r"^(FAIL|ERROR): (\w+) \(([\w.]+)\)", re.M)
STATUS_LINE = re.compile(r"^(OK|FAILED)(?: \(([^)]*)\))?$", re.M)


def run_suite(source_text, suite_name):
    """Run one suite against one version of shipping.py.

    Returns (status, detail): status is "passes", "KILLED", "INVALID" or "HARNESS".
    """
    try:
        compile(source_text, "shipping.py", "exec")
    except SyntaxError as exc:
        return "INVALID", f"does not compile: {exc.msg}"

    with tempfile.TemporaryDirectory(prefix="mutant_") as tmp:
        with open(os.path.join(tmp, "shipping.py"), "w", encoding="utf-8") as f:
            f.write(source_text)
        shutil.copy(os.path.join(HERE, SUITES[suite_name]), tmp)
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "-v", SUITES[suite_name][:-3]],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        except subprocess.TimeoutExpired:
            return "HARNESS", "timed out after 60 seconds"
        except OSError as exc:
            return "HARNESS", f"could not start the runner: {exc}"

    out = proc.stdout + proc.stderr
    summary = re.search(r"^Ran (\d+) tests?", out, re.M)
    if not summary:
        return "HARNESS", "no unittest summary line in the output"
    ran = int(summary.group(1))
    if ran != EXPECTED_RAN[suite_name]:
        return "HARNESS", f"ran {ran} tests, expected {EXPECTED_RAN[suite_name]}"

    results = STATUS_LINE.findall(out)
    if not results:
        return "HARNESS", "no OK or FAILED line in the output"
    verdict, counts = results[-1]
    counts = dict(re.findall(r"(failures|errors)=(\d+)", counts))
    reported = int(counts.get("failures", 0)) + int(counts.get("errors", 0))

    if proc.returncode == 0 and verdict == "OK":
        return "passes", []
    if proc.returncode != 1 or verdict != "FAILED":
        return "HARNESS", f"exit code {proc.returncode} with status line {verdict!r}"

    # Every FAIL or ERROR line must come from the suite's own test methods; an
    # import or collection problem shows up as an ERROR in unittest.loader instead.
    lines = FAILURE_LINE.findall(out)
    if len(lines) != reported:
        return "HARNESS", f"report says {reported} failures and errors, found {len(lines)} lines"
    outside = [name for _kind, name, owner in lines if "Tests." not in owner]
    if outside:
        return "HARNESS", f"failures outside the suite's tests: {', '.join(outside)}"
    return "KILLED", [name for _kind, name, _owner in lines]


def main():
    with open(SOURCE, encoding="utf-8") as f:
        original = f.read()

    for name in SUITES:
        status, detail = run_suite(original, name)
        if status != "passes":
            raise SystemExit(f"original code does not pass the {name} suite ({status}: {detail}); stop")
    print("original code passes both suites")
    print()

    rows = []
    for m in MUTANTS:
        count = original.count(m["old"])
        if count != 1:
            raise SystemExit(f"{m['id']}: fragment occurs {count} times, expected 1")
        mutated = original.replace(m["old"], m["new"], 1)
        results = {name: run_suite(mutated, name) for name in SUITES}
        rows.append((m, results))

    print(f"{'id':4} {'baseline':9} {'improved':9} description")
    for m, results in rows:
        note = " (equivalent, excluded)" if m.get("equivalent") else ""
        print(f"{m['id']:4} {results['baseline'][0]:9} {results['improved'][0]:9} {m['desc']}{note}")

    print()
    print("tests that killed each mutant:")
    for m, results in rows:
        if m.get("equivalent"):
            continue
        for name in SUITES:
            status, detail = results[name]
            if status == "KILLED":
                print(f"  {m['id']} {name}: {', '.join(detail)}")

    print()
    counted = [(m, r) for m, r in rows if not m.get("equivalent")]
    for name in SUITES:
        killed = sum(1 for _, r in counted if r[name][0] == "KILLED")
        print(f"{name}: killed {killed} of {len(counted)} non-equivalent mutants")
    print()
    for m, _ in rows:
        if m.get("equivalent"):
            print(f"{m['id']} excluded as equivalent: {m['why']}")

    problems = [
        (m["id"], name, status, detail)
        for m, results in rows
        for name, (status, detail) in results.items()
        if status in ("HARNESS", "INVALID")
    ]
    if problems:
        print()
        for mid, name, status, detail in problems:
            print(f"PROBLEM {mid} {name}: {status}: {detail}")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
