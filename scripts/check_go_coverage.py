#!/usr/bin/env python3
"""F1-S2: require fresh, per-package Go statement coverage."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MINIMUM = {"chunking": 93, "config": 85, "observability": 95, "subjects": 100, "runtimehttp": 70}
BLOCK = re.compile(
    r"(?P<span>campusclaw/backend/internal/(?P<package>[^/]+)/[^/\s]+\.go:"
    r"\d+\.\d+,\d+\.\d+)\s+(?P<statements>\d+)\s+(?P<hit>[01])"
)


def read_coverage(profile):
    lines = profile.splitlines()
    if not lines or lines[0] != "mode: set":
        raise ValueError("缺少 Go statement profile 或 mode: set 表头")
    totals = dict.fromkeys(MINIMUM, 0)
    covered = dict.fromkeys(MINIMUM, 0)
    blocks = {}
    for number, line in enumerate(lines[1:], 2):
        block = BLOCK.fullmatch(line)
        if block is None or block["package"] not in MINIMUM:
            raise ValueError(f"profile 第 {number} 行含非法或范围外的覆盖块")
        span, package, size = block["span"], block["package"], int(block["statements"])
        _, previous_size, previous_hit = blocks.get(span, (package, size, False))
        if size != previous_size:
            raise ValueError(f"profile 第 {number} 行的重复覆盖块语句数不一致")
        blocks[span] = (package, size, previous_hit or block["hit"] == "1")
    for package, size, hit in blocks.values():
        totals[package] += size
        if hit:
            covered[package] += size
    return totals, covered


def check_profile(profile):
    totals, covered = read_coverage(profile)
    passed = True
    for package, minimum in MINIMUM.items():
        total, hits = totals[package], covered[package]
        if not total:
            print(f"FAIL {package}: profile 无可计语句")
            passed = False
            continue
        enough = hits > 0 and 100 * hits >= minimum * total
        print(f"{'PASS' if enough else 'FAIL'} {package}: {hits}/{total} "
              f"({100 * hits / total:.2f}%), 最低 {minimum}%" + ("，无语句执行" if not hits else ""))
        passed &= enough
    return 0 if passed else 1


def main():
    command = [
        "docker", "run", "--rm", "-e", "GOMAXPROCS=2",
        "-v", f"{ROOT / 'backend'}:/src:ro", "-v", "campusclaw-team-gomod:/go/pkg/mod",
        "-v", "campusclaw-team-gocache:/root/.cache/go-build", "-w", "/src", "golang:1.27.4-alpine",
        "sh", "-ec", 'go test -count=1 -covermode=set -coverprofile=/tmp/coverage.out "$@" >&2; '
        'cat /tmp/coverage.out', "sh", *(f"./internal/{package}" for package in MINIMUM),
    ]
    try:
        run = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=True)
        return check_profile(run.stdout)
    except subprocess.CalledProcessError as error:
        print(f"FAIL Go coverage: 测试容器退出 {error.returncode}", file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(f"FAIL Go coverage: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
