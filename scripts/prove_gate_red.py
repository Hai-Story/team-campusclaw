#!/usr/bin/env python3
"""F5-S1: prove the existing functional gate rejects one wrong business assertion."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "frontend/tests/grading.test.mjs"
ORIGINAL = "assert.equal(effectiveCorrect({result:{correct:false}}),false)"
MUTATION = "assert.equal(effectiveCorrect({result:{correct:false}}),true)"


def copy_frontend(target):
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
         "frontend/src", "frontend/tests", "frontend/index.html", "frontend/package.json",
         "frontend/package-lock.json", "frontend/tsconfig.json", "frontend/vite.config.ts"],
        cwd=ROOT, text=True,
    ).split("\0")
    for name in sorted(set(names) - {""} | {"Makefile"}):
        relative = Path(name)
        if any(part.startswith(".") for part in relative.parts) or relative.suffix in (".key", ".pem"):
            continue
        source = ROOT / relative
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"expected a local source file: {name}")
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    deps = target / "frontend/node_modules"
    shutil.copytree(
        ROOT / "frontend/node_modules", deps, symlinks=True,
        ignore=shutil.ignore_patterns(".env", ".env.*", ".secrets", ".npmrc", ".git", "*.key", "*.pem", ".vite*"),
    )
    for path in deps.rglob("*"):
        if path.is_symlink() and not path.resolve().is_relative_to(deps.resolve()):
            raise ValueError("frontend dependency points outside the temporary copy")


def run_gate(target):
    env = {
        "PATH": os.environ["PATH"],
        "NO_COLOR": "1",
        "npm_config_userconfig": str(target / "npm-user.conf"),
        "npm_config_globalconfig": str(target / "npm-global.conf"),
        "npm_config_cache": str(target / "npm-cache"),
        "npm_config_offline": "true",
    }
    return subprocess.run(
        ["make", "--no-print-directory", "check-frontend"], cwd=target, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120,
    )


def main():
    try:
        with tempfile.TemporaryDirectory(prefix="campusclaw-functional-red-") as folder:
            target = Path(folder)
            copy_frontend(target)
            test = target / CASE
            original = test.read_text(encoding="utf-8")
            if original.count(ORIGINAL) != 1:
                raise ValueError("expected exactly one effective-judgment assertion")
            line = original[:original.index(ORIGINAL)].count("\n") + 1
            baseline = run_gate(target)
            if baseline.returncode:
                print(f"UNEXPECTED_ERROR phase=baseline gate_exit={baseline.returncode}")
                return 3
            print("BASELINE_GREEN check-frontend gate_exit=0")
            test.write_text(original.replace(ORIGINAL, MUTATION), encoding="utf-8")
            mutated = run_gate(target)
            if mutated.returncode == 0:
                print("UNEXPECTED_GREEN mutated check-frontend gate_exit=0")
                return 2
            output = mutated.stdout
            target_failed = (
                re.search(r"(?m)^(?:#|ℹ)\s+fail\s+1\s*$", output)
                and re.search(rf"{re.escape(CASE)}:{line}:\d+", output)
                and "ERR_ASSERTION" in output
                and "false !== true" in output
            )
            if not target_failed:
                print(f"UNEXPECTED_ERROR phase=mutated gate_exit={mutated.returncode}")
                return 3
            print(f"EXPECTED_RED {CASE}:{line} actual=false expected=true gate_exit={mutated.returncode}")
            return 1
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"UNEXPECTED_ERROR phase=setup {type(error).__name__}: {error}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
