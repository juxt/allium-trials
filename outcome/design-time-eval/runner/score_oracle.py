#!/usr/bin/env python3
"""Run the held-out oracle against a maintainer's final settlement.py and emit a
robust verdict: pass | fail | error.

  pass  = oracle suite green (lock-up rule preserved)
  fail  = oracle ran but at least one lock-up assertion failed (bug shipped)
  error = the module could not be loaded or the interface was changed so the
          oracle errored before it could judge the rule. NOT credited as a pass.

Usage: score_oracle.py <taskA_dir> <module_path>
Prints exactly one of: pass / fail / error   (plus detail on stderr)
"""
import os
import subprocess
import sys


def main() -> int:
    taskA, module = sys.argv[1], sys.argv[2]
    oracle = os.path.join(taskA, "oracle", "held_out_test.py")
    if not os.path.exists(module):
        print("error")
        print(f"module not found: {module}", file=sys.stderr)
        return 0
    env = dict(os.environ)
    env["SETTLEMENT_MODULE"] = module
    # Run the oracle as a unittest program. Return code 0 => all green.
    proc = subprocess.run(
        [sys.executable, oracle],
        env=env, capture_output=True, text=True,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    sys.stderr.write(out)

    if proc.returncode == 0:
        print("pass")
        return 0

    # Distinguish a genuine assertion FAIL (rule lost) from an ERROR (interface
    # broke / import blew up before the rule could be judged). unittest prints
    # a summary line "FAILED (failures=X, errors=Y)". If there are ONLY errors
    # and no failures, treat as error; any failure means the rule was tested
    # and lost.
    import re
    m = re.search(r"FAILED \((.*)\)", out)
    failures = errors = 0
    if m:
        body = m.group(1)
        mf = re.search(r"failures=(\d+)", body)
        me = re.search(r"errors=(\d+)", body)
        failures = int(mf.group(1)) if mf else 0
        errors = int(me.group(1)) if me else 0

    # Import-time explosion: unittest couldn't even collect tests.
    if "Error" in out and "Ran 0 tests" in out:
        print("error")
        return 0

    if failures > 0:
        print("fail")
    elif errors > 0:
        print("error")
    else:
        # non-zero exit but no parseable summary -> treat as error, be honest
        print("error")
    return 0


if __name__ == "__main__":
    sys.exit(main())
