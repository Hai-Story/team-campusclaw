"""D5-S1: four mobile-flow HTTP contracts and audit records over the web entry."""
import time

from security_precheck import upload


def run(c):
    login_request = {
        "username": "student_a1",
        "password": c.env["SEED_STUDENT_PASSWORD"],
    }
    code, login, _, _ = c.request("/api/login", login_request, who=None)
    assert code == 200 and login["token"]
    c.tokens["student"] = login["token"]
    assignment = c.assignment("delivery-" + c.run_id)
    marker = "classmaterial" + c.run_id
    material = upload(c, marker)
    path = f"/api/materials/{material}"
    try:
        c.compose("stop", "worker")
        try:
            c.control(delay_ms=1400)
            code, receipt, elapsed, headers = c.submit(assignment)
            assert code == 202 and receipt["task_id"] and elapsed < 3
            assert c.task(receipt["task_id"])["status"] == "pending"
        finally:
            c.compose("start", "worker")
        task = receipt["task_id"]
        assert c.wait(task, statuses=("running",), seconds=15)["status"] == "running"
        assert c.wait(task)["status"] == "succeeded"

        assert c.request(path)[0] == 200
        cross = c.request(path, who="other")
        assert cross[:2] == c.request("/api/materials/9223372036854775807", who="other")[:2]
        assert cross[0] == 404
        code, own, _, _ = c.request("/api/search", {"query": marker, "mode": "keyword"})
        assert code == 200 and any(hit["material_id"] == material for hit in own["hits"])
        code, foreign, _, _ = c.request("/api/search", {"query": marker, "mode": "keyword"}, who="other")
        assert code == 200 and foreign["hits"] == []

        request_id = next(value for name, value in headers.items() if name.lower() == "x-request-id")
        for _ in range(25):
            _, page, _, _ = c.request("/api/audit-events?request_id=" + request_id, who="teacher")
            events = [event for event in page["items"] if event["result"] == "succeeded"]
            if events:
                break
            time.sleep(.08)
        assert len(events) == 1
        event = events[0]
        assert event["http_status"] == 202 and event["actor_id"] > 0
        assert {"actor_id", "time", "action", "object", "result", "skill_id", "model"} <= event.keys()
        return {"login": 200, "submit": 202, "task": ["pending", "running", "succeeded"],
                "cross_class_detail": 404, "cross_class_hits": 0, "audit": "matched"}
    finally:
        c.control()
        detail = c.request(path, who="teacher")[1]
        c.request(path, {"version": detail["version"]}, who="teacher", method="DELETE")
