#!/usr/bin/env python3
"""D4-S1: compare receive/list/search capacity in a dedicated synthetic Compose stack."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import http.client
import json
import math
import os
from pathlib import Path
import sys
import threading
import time
import uuid

from common import Context, ROOT
from security_precheck import upload

INDEX = "idx_grade_assignment_subject"
DDL = ROOT / "backend/internal/grading/migrations/006_assignment_subject_index.sql"


def bounded(name, default, low, high):
    value = int(os.getenv(name, str(default)))
    if not low <= value <= high:
        raise ValueError(f"{name} 必须在 {low}–{high} 内")
    return value


def request(conn, mode, token, assignment, marker):
    headers = {"Authorization": "Bearer " + token}
    if mode == "submit":
        headers.update({"Content-Type": "application/json", "Idempotency-Key": uuid.uuid4().hex})
        method, path, body, expected = "POST", f"/api/assignments/{assignment}/submissions", '{"answer":"2"}', 202
    elif mode == "query":
        method, path, body, expected = "GET", "/api/assignments?subject=math", None, 200
    else:
        headers["Content-Type"] = "application/json"
        method, path, body, expected = "POST", "/api/search", json.dumps({"query": marker, "mode": "keyword"}), 200
    conn.request(method, path, body, headers)
    response = conn.getresponse()
    data = response.read()
    if response.status != expected:
        return f"http_{response.status}"
    payload = json.loads(data)
    if mode == "submit":
        return None if payload.get("task_id") and payload.get("submission_id") else "invalid_receipt"
    if mode == "search":
        return None if payload["hits"] else "no_hits"
    items = payload["items"]
    return None if len(items) == 20 and all(item["subject"] == "math" for item in items) else "invalid_page"


def run_stage(c, mode, vus, seconds, assignment, marker):
    token = c.token("student")
    with_connection = lambda: http.client.HTTPConnection("127.0.0.1", c.port, timeout=10)
    # The warm-up is outside the measured interval, once for each endpoint and stage.
    warmup = with_connection()
    try:
        for _ in range(5):
            error = request(warmup, mode, token, assignment, marker)
            assert error is None, f"{mode} warm-up failed: {error}"
    finally:
        warmup.close()
    start = 0

    def release():
        nonlocal start
        start = time.monotonic()

    gate = threading.Barrier(vus, action=release, timeout=20)

    def worker():
        timings, failures = [], Counter()
        conn = with_connection()
        gate.wait()
        try:
            while time.monotonic() < start + seconds:
                begin = time.monotonic()
                try:
                    failure = request(conn, mode, token, assignment, marker)
                except (OSError, ValueError, KeyError, http.client.HTTPException) as error:
                    conn.close()
                    conn = with_connection()
                    failure = type(error).__name__
                timings.append((time.monotonic() - begin) * 1000)
                if failure:
                    failures[failure] += 1
        finally:
            conn.close()
        return timings, failures

    with ThreadPoolExecutor(max_workers=vus) as pool:
        result = list(pool.map(lambda _: worker(), range(vus)))
    elapsed = time.monotonic() - start
    timings = sorted(ms for samples, _ in result for ms in samples)
    failure_types = sum((failures for _, failures in result), Counter())
    errors = sum(failure_types.values())
    return {
        "mode": mode, "vus": vus, "duration_seconds": seconds, "elapsed_seconds": round(elapsed, 3),
        "requests": len(timings), "errors": errors, "failure_types": dict(failure_types), "throughput": round(len(timings) / elapsed, 2),
        "p95_ms": round(timings[math.ceil(len(timings) * .95) - 1], 2),
        "error_rate_percent": round(100 * errors / len(timings), 3),
    }


def seed(c, count, prefix):
    digits = "(SELECT 0 AS n UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9)"
    numbered = "SELECT a.n+10*b.n+100*d.n+1000*e.n+10000*f.n AS n FROM " + " JOIN ".join(
        digits + " " + alias for alias in "abdef"
    )
    for subject, amount in (("math", 24), ("physics", count)):
        c.sql(f"""INSERT INTO grade_assignments(class_id,created_by,subject,title,question,expected_answer,max_score)
            SELECT u.class_id,u.id,'{subject}',CONCAT('{prefix}', '{subject}-',nums.n),'合成性能验证题目','2',10
            FROM users u CROSS JOIN ({numbered}) nums
            WHERE u.username='teacher_a' AND nums.n<{amount} ORDER BY nums.n;""")
    assert int(c.sql(f"SELECT COUNT(*) FROM grade_assignments WHERE title LIKE '{prefix}%'")[0][0]) == count + 24


def plan(c):
    return c.sql("""EXPLAIN SELECT id,class_id,subject,title,question,expected_answer,max_score,created_at
        FROM grade_assignments WHERE class_id=(SELECT class_id FROM users WHERE username='teacher_a')
        AND subject='math' AND NOT EXISTS
        (SELECT 1 FROM published_paper_questions p WHERE p.assignment_id=grade_assignments.id)
        ORDER BY id DESC LIMIT 20;""")


def saturation(rows):
    def reached(a, b):
        return b["throughput"] < a["throughput"] * 1.1 and b["p95_ms"] >= a["p95_ms"] * 1.3
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        if reached(a, b) and all(later["throughput"] < b["throughput"] * 1.1 for later in rows[i + 2:]):
            return b["vus"]
    return None


@contextmanager
def restore_index(c):
    try:
        yield
    finally:
        found = c.sql(f"""SELECT COUNT(*) FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='grade_assignments' AND INDEX_NAME='{INDEX}'""")
        if found[0][0] == "0":
            c.sql(DDL.read_text())


def compare(c, settings):
    rows, modes, stages, short, peak = settings
    fixture = "bench-" + c.run_id + "-"
    marker = "benchmaterial" + c.run_id
    material = None
    result = {"settings": {"history": rows, "modes": modes, "vus": stages, "short_seconds": short, "peak_seconds": peak,
                           "warmup_per_stage": 5, "connection": "HTTP/1.1 keep-alive",
                           "mysql": c.sql("SELECT VERSION()")[0][0]},
              "rounds": {}}
    c.token("teacher")
    c.token("student")
    try:
        material = upload(c, marker)
        seed(c, rows, fixture)
        c.compose("stop", "worker", "relay")
        try:
            with restore_index(c):
                c.sql(f"ALTER TABLE grade_assignments DROP INDEX {INDEX}, ALGORITHM=INPLACE, LOCK=NONE;")
                for phase in ("before", "after"):
                    if phase == "after":
                        c.sql(DDL.read_text())
                    c.sql("ANALYZE TABLE grade_assignments")
                    round_result = {"plan": plan(c), "metrics": [], "saturation": {}}
                    result["rounds"][phase] = round_result
                    for mode in modes:
                        assignment = c.assignment(f"bench-intake-{phase}-{c.run_id}")
                        metrics = []
                        for vus in stages:
                            sample = run_stage(c, mode, vus, peak if vus == stages[-1] else short, assignment, marker)
                            metrics.append(sample)
                            print(phase, json.dumps(sample), flush=True)
                        c.discard(assignment)
                        round_result["metrics"].extend(metrics)
                        round_result["saturation"][mode] = saturation(metrics)
                assert len(result["rounds"]["before"]["metrics"]) == len(result["rounds"]["after"]["metrics"])
        finally:
            c.compose("start", "worker", "relay")
    finally:
        c.sql(f"DELETE FROM grade_assignments WHERE title LIKE '{fixture}%';")
        if material:
            path = f"/api/materials/{material}"
            detail = c.request(path, who="teacher")[1]
            c.request(path, {"version": detail["version"]}, who="teacher", method="DELETE")
    return result


def main():
    c = Context()
    if not c.env["COMPOSE_PROJECT_NAME"].endswith("-bench"):
        raise SystemExit("只允许在专用 --test-instance bench（或自定义名称以 -bench 结尾）隔离栈运行")
    stages = tuple(int(x) for x in os.getenv("BENCH_VUS", "1,5,10,20").split(","))
    if not stages or not all(1 <= v <= 40 for v in stages) or tuple(sorted(set(stages))) != stages:
        raise SystemExit("BENCH_VUS 必须为严格递增的 1–40 并发档位")
    modes = tuple(os.getenv("BENCH_MODES", "submit,query,search").split(","))
    if not modes or len(modes) != len(set(modes)) or any(mode not in {"submit", "query", "search"} for mode in modes):
        raise SystemExit("BENCH_MODES 必须选用 submit、query、search 中互不重复的路径")
    settings = (bounded("BENCH_ROWS", 40000, 100, 99999), modes, stages,
                bounded("BENCH_SHORT_SECONDS", 8, 1, 120),
                bounded("BENCH_PEAK_SECONDS", 60, 1, 120))
    try:
        result = compare(c, settings)
    finally:
        c.cleanup()
    path = ROOT / "output/bench-delivery.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return int(any(sample["errors"] for phase in result["rounds"].values() for sample in phase["metrics"]))


if __name__ == "__main__":
    sys.exit(main())
