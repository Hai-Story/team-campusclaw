#!/usr/bin/env python3
"""F4-S1/S2: run the resident cases and summarize their real exit statuses."""

import subprocess
import sys

from common import ROOT


def case(test_filter):
    return ("apitest/run_all.py", "--suite", "api", "--case", test_filter)


RISKS = (
    ("并发租约/重投", (("tasks", case("api/tasks/GET.py")),)),
    ("作答事务回滚/恢复", (("assignments", case("api/assignments/POST.py")),
                         ("submissions", case("api/submissions/POST.py")))),
    ("权限同形404/无写入", (("SEC-01–04", ("apitest/security_precheck.py", "--authz-only")),
                           ("audit-events", case("api/audit-events/GET.py")))),
)


def docker_ready():
    try:
        return subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            cwd=ROOT, capture_output=True, timeout=15,
        ).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def main():
    ready = docker_ready()
    passed = True
    for name, commands in RISKS:
        if not ready:
            print(f"FAIL {name}（Docker 依赖不可达）", flush=True)
            passed = False
            continue
        outcomes = []
        for label, args in commands:
            try:
                result = subprocess.run(
                    [sys.executable, *args], cwd=ROOT,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                outcomes.append((label, result.returncode))
            except OSError:
                outcomes.append((label, "未启动"))
        success = all(code == 0 for _, code in outcomes)
        detail = "，".join(f"{label}={code}" for label, code in outcomes)
        print(f"{'PASS' if success else 'FAIL'} {name}（{detail}）", flush=True)
        passed &= success
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
