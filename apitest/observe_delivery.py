#!/usr/bin/env python3
"""D2-S1 / D3-S1 / D3-S2: run observer evidence in a dedicated fixture deployment."""
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from common import Context, ROOT


def wait_for(probe, seconds=65):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = probe()
        if result:
            return result
        time.sleep(1)
    raise TimeoutError("未在时限内观察到运行信号")


def run(c):
    port = int(c.env.get("OPS_PORT", "19090"))
    if not 1024 <= port <= 65535:
        raise ValueError("运维端口越界")
    base = f"http://127.0.0.1:{port}"
    assert c.compose("port", "observe", "9090") == f"127.0.0.1:{port}"

    def observer(path="/timeline", headers=None):
        try:
            with urlopen(Request(base + path, headers=headers or {}), timeout=5) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, None

    assert observer("/timeline?hours=7")[0] == 400
    assert observer(headers={"Sec-Fetch-Site": "cross-site"})[0] == 403
    assert c.request("/internal/ops-metrics", who=None)[0] == 404
    internal_statuses = json.loads(c.compose("exec", "-T", "observe", "python3", "-c", """
import json, os
from urllib.error import HTTPError
from urllib.request import Request, urlopen
base = 'http://api:' + os.environ['API_PORT'] + '/internal/ops-metrics'
results = []
for query, headers in [('', {}), ('?bad=1', {'Authorization': 'Bearer ' + os.environ['OPS_READ_TOKEN']})]:
    try:
        with urlopen(Request(base + query, headers=headers), timeout=5) as res:
            results.append(res.status)
    except HTTPError as err:
        results.append(err.code)
print(json.dumps(results))
"""))
    assert internal_statuses == [404, 400]

    def latest_samples():
        value = observer()[1]
        return value["samples"] if value else []

    initial = wait_for(lambda: latest_samples() and latest_samples()[-1]["metrics"])
    start = int(time.time())
    aid = c.assignment("observe-" + c.run_id)
    walk = None
    try:
        c.control(correct=False)
        code, receipt, _, _ = c.submit(aid, answer="3")
        assert code == 202
        c.wait(receipt["task_id"])
        code, walk, _, _ = c.request("/api/walkthroughs", {"assignment_id": aid, "client_key": c.run_id})
        assert code == 201
        path = f'/api/walkthroughs/{walk["id"]}/turns'
        body = {"content": "先解释我用到的条件。", "action": "discuss", "expected_version": 1, "client_key": c.run_id + "-turn"}
        code, stream, _, _ = c.request(path, body)
        assert code == 200 and "event: done" in stream
        code, explanation, _, _ = c.request(f'/api/submissions/{receipt["submission_id"]}/explanation', {})
        assert code == 200 and explanation["status"] == "generated"
        c.control(walk_response={"response": "最终答案是2", "summary": "合成错误", "improvements": ["回顾"]})
        code, stream, _, _ = c.request(path, {**body, "expected_version": 2, "client_key": c.run_id + "-failure"})
        assert code == 200 and "event: error" in stream

        def increased():
            rows = latest_samples()
            if not rows or rows[-1]["time"] < start:
                return
            metrics = rows[-1]["metrics"]
            if not metrics:
                return
            for skill in ("solve-guide", "grade-homework", "mistake-explanation"):
                if metrics["skill_invocations"][skill]["succeeded"] < initial["skill_invocations"][skill]["succeeded"] + 1:
                    return
            if metrics["skill_invocations"]["solve-guide"]["failed"] > initial["skill_invocations"]["solve-guide"]["failed"]:
                return metrics

        metrics = wait_for(increased)
    finally:
        if isinstance(walk, dict) and walk.get("id"):
            c.sql("DELETE FROM walkthroughs WHERE id=" + str(int(walk["id"])))
        c.control()

    assert c.request("/health", who=None)[0] == 200
    existing_alerts = {row["id"] for row in observer()[1]["alerts"]}
    c.compose("stop", "qdrant")
    try:
        assert c.request("/health", who=None)[0] == 503
        assert c.request("/live", who=None)[0] == 200
        alert = wait_for(lambda: next((event for event in observer()[1]["alerts"]
                                       if event["id"] not in existing_alerts and event["recovered"] is None), None))
        recent = [value for value in latest_samples() if value["time"] <= alert["fired"]][-3:]
        assert len(recent) == 3 and all(not value["ready"] for value in recent)
        assert len({row["time"] for row in recent}) == 3
        assert alert["dashboard"] == "/#alerts"
    finally:
        c.compose("start", "qdrant")
    wait_for(lambda: c.request("/health", who=None)[0] == 200)
    recovered = wait_for(lambda: next((event for event in observer()[1]["alerts"]
                                       if event["id"] == alert["id"] and event["recovered"] is not None), None))
    assert len([event for event in observer()[1]["alerts"] if event["id"] not in existing_alerts]) == 1
    return {"skill_signals": metrics, "health": [200, 503, 200], "live_during_outage": 200,
            "internal": internal_statuses, "failed_samples": [row["time"] for row in recent], "notice": recovered}


if __name__ == "__main__":
    context = Context()
    try:
        evidence = run(context)
    finally:
        context.cleanup()
    path = ROOT / "output/observe-delivery.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(evidence, ensure_ascii=False))
