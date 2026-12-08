"""F2-S1/S2: bounded use of the shipped indexes on the actual page SQL."""

import json
import re

from common import ROOT

NOISE_ROWS = 3072
ASSIGNMENTS = 24
AUDITS = 32
LIMIT, OFFSET = 10, 10
MAX_PLAN_ROWS = 512
FROM, TO = "2001-01-02 00:00:00", "2001-01-02 00:00:31"
DIGITS = "(" + " UNION ALL ".join(f"SELECT {digit} AS digit" for digit in range(10)) + ")"
NUMBERS = "(SELECT a.digit + 10*b.digit + 100*d.digit + 1000*e.digit AS n FROM " + " CROSS JOIN ".join(
    f"{DIGITS} AS {alias}" for alias in "abde"
) + ") AS numbers"


def assignment_rows(marker, class_var, subject, kind, count):
    return f"""INSERT INTO grade_assignments
        (class_id,created_by,subject,title,question,expected_answer,max_score)
        SELECT {class_var},@actor,'{subject}',CONCAT('{marker}-{kind}-',n),'1+1','2',10
        FROM {NUMBERS} WHERE n<{count} ORDER BY n;"""


def audit_rows(marker, class_var, kind, when, count):
    return f"""INSERT INTO operation_audit_events(event_key,class_id,actor_id,created_at,action,result,payload)
        SELECT CONCAT('{marker}-{kind}-',n),{class_var},@actor,{when},'plan','succeeded',JSON_OBJECT()
        FROM {NUMBERS} WHERE n<{count} ORDER BY n;"""


def seed(c, marker):
    in_window = f"DATE_ADD('{FROM}',INTERVAL MOD(n,{AUDITS}) SECOND)"
    outside = f"IF(n<{NOISE_ROWS // 2},'2001-01-01 00:00:00','2001-01-03 00:00:00')"
    result = c.sql(f"""START TRANSACTION;
        INSERT INTO classes(name) VALUES ('{marker}-target'),('{marker}-other');
        SET @target=(SELECT id FROM classes WHERE name='{marker}-target'),
            @other=(SELECT id FROM classes WHERE name='{marker}-other'),
            @actor=(SELECT id FROM users WHERE username='teacher_a');
        {assignment_rows(marker, '@target', 'physics', 'different-subject', NOISE_ROWS)}
        {assignment_rows(marker, '@other', 'math', 'different-class', NOISE_ROWS)}
        {assignment_rows(marker, '@target', 'math', 'match', ASSIGNMENTS)}
        INSERT INTO published_papers(class_id,created_by,draft_version,subject,title,total_score)
            VALUES (@target,@actor,1,'math','{marker}-paper',10);
        SET @paper=LAST_INSERT_ID();
        INSERT INTO published_paper_questions(paper_id,position,assignment_id,item_json)
            SELECT @paper,1,id,JSON_OBJECT() FROM grade_assignments
            WHERE class_id=@target AND title='{marker}-match-{ASSIGNMENTS - 1}';
        {audit_rows(marker, '@target', 'outside', outside, NOISE_ROWS)}
        {audit_rows(marker, '@other', 'different-class', in_window, NOISE_ROWS)}
        {audit_rows(marker, '@target', 'match', in_window, AUDITS)}
        COMMIT;
        SELECT @target;""")
    return int(result[0][0])


def remove_fixture(c, marker):
    names = f"name IN ('{marker}-target','{marker}-other')"
    classes = f"class_id IN (SELECT id FROM classes WHERE {names})"
    project_rows = f"{classes} AND title LIKE '{marker}-%'"
    audit_rows = f"{classes} AND event_key LIKE '{marker}-%'"
    remaining = c.sql(f"""START TRANSACTION;
        DELETE FROM published_papers WHERE {project_rows};
        DELETE FROM grade_assignments WHERE {project_rows};
        DELETE FROM operation_audit_events WHERE {audit_rows};
        DELETE FROM classes WHERE {names};
        COMMIT;
        SELECT (SELECT COUNT(*) FROM classes WHERE {names}),
               (SELECT COUNT(*) FROM published_papers WHERE title LIKE '{marker}-%'),
               (SELECT COUNT(*) FROM grade_assignments WHERE title LIKE '{marker}-%'),
               (SELECT COUNT(*) FROM operation_audit_events WHERE event_key LIKE '{marker}-%');""")
    assert remaining == [["0", "0", "0", "0"]], "query-plan fixtures remain after cleanup"


def go_sql(relative_path, name):
    source = (ROOT / relative_path).read_text(encoding="utf-8")
    matches = re.findall(rf"(?m)^const {name} = `([^`]+)`$", source)
    assert len(matches) == 1, f"missing or ambiguous Go SQL constant {relative_path}: {name}"
    return matches[0]


def mysql_value(value):
    if isinstance(value, int):
        return str(value)
    return f"CONVERT(X'{value.encode('utf-8').hex()}' USING utf8mb4)"


def execute(c, sql, params):
    variables = [f"@plan_param_{i}" for i in range(len(params))]
    bindings = [f"{key}={mysql_value(value)}" for key, value in zip(variables, params)]
    bindings.append(f"@page_query={mysql_value(sql)}")
    return c.sql(f"SET {','.join(bindings)}; PREPARE page_plan FROM @page_query; "
                 f"EXECUTE page_plan USING {','.join(variables)};")


def table_accesses(node):
    if isinstance(node, dict):
        if "table_name" in node:
            yield node
        for child in node.values():
            yield from table_accesses(child)
    elif isinstance(node, list):
        for child in node:
            yield from table_accesses(child)


def verify_page(c, sql, params, table, index, key_parts, expected_ids):
    raw = execute(c, "EXPLAIN FORMAT=JSON " + sql, params)
    plan = json.loads("\n".join("\t".join(line) for line in raw))
    accesses = list(table_accesses(plan))
    full_scans = [entry["table_name"] for entry in accesses if entry.get("access_type") == "ALL"]
    assert not full_scans, (table, "full table scans", full_scans)
    matches = [entry for entry in accesses if entry["table_name"] == table]
    assert len(matches) == 1, f"{table}: expected one table access, got {len(matches)}"
    access = matches[0]
    observed = {key: access.get(key) for key in ("key", "access_type", "used_key_parts", "rows_examined_per_scan")}
    assert observed["key"] == index and observed["access_type"] in ("ref", "range"), (table, observed)
    used = observed["used_key_parts"] or []
    assert used[:len(key_parts)] == key_parts, (table, observed)
    estimate = observed["rows_examined_per_scan"]
    assert type(estimate) is int and 1 <= estimate <= MAX_PLAN_ROWS, (table, observed)
    page = [int(row[0]) for row in execute(c, sql, params)]
    assert page == expected_ids and len(page) == LIMIT, f"{table}: unexpected IDs on page two"
    return {**observed, "full_table_scans": 0}


def run(c):
    marker = f"plan-{c.run_id}"
    assignment = go_sql("backend/internal/grading/store.go", "assignmentPageSQL")
    audit_source = "backend/internal/auditlog/query.go"
    audit = go_sql(audit_source, "auditListPageSQL") % go_sql(audit_source, "auditListScopeSQL")
    try:
        class_id = seed(c, marker)
        grades = [int(row[0]) for row in c.sql(f"""SELECT id FROM grade_assignments
            WHERE class_id={class_id} AND title LIKE '{marker}-match-%' ORDER BY id DESC;""")]
        audits = [int(row[0]) for row in c.sql(f"""SELECT id FROM operation_audit_events
            WHERE class_id={class_id} AND event_key LIKE '{marker}-match-%' ORDER BY id DESC;""")]
        assert len(grades) == ASSIGNMENTS and len(audits) == AUDITS, "selective fixtures incomplete"
        tables = ("grade_assignments", "operation_audit_events")
        stats = c.sql(f"ANALYZE TABLE {', '.join(tables)};")
        analyzed = {row[0].rsplit(".", 1)[-1] for row in stats if row[1:] == ["analyze", "status", "OK"]}
        assert analyzed == set(tables), "ANALYZE TABLE did not update both fixtures"
        result = {
            "assignments": verify_page(c, assignment, (class_id, "math", LIMIT, OFFSET), tables[0],
                                       "idx_grade_assignment_subject", ["class_id", "subject"],
                                       grades[1 + OFFSET:1 + OFFSET + LIMIT]),
            "audit": verify_page(c, audit, (class_id, FROM, TO, audits[1], LIMIT, OFFSET), tables[1],
                                 "audit_class_time", ["class_id", "created_at"],
                                 audits[1 + OFFSET:1 + OFFSET + LIMIT]),
        }
    finally:
        remove_fixture(c, marker)
    return {**result, "fixture_rows_per_table": [2 * NOISE_ROWS + ASSIGNMENTS, 2 * NOISE_ROWS + AUDITS],
            "page_size": LIMIT, "offset": OFFSET, "cleanup": "completed"}
