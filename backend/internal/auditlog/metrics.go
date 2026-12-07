package auditlog

import (
	"context"
	"database/sql"
	"errors"
	"sort"
	"strings"

	"github.com/go-sql-driver/mysql"
)

// EnsureMetricsIndex adds the time range index without modifying audit facts.
func EnsureMetricsIndex(db *sql.DB) error {
	var exists bool
	err := db.QueryRow(`SELECT EXISTS(SELECT 1 FROM information_schema.STATISTICS
		WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='operation_audit_events' AND INDEX_NAME='audit_observe_time')`).Scan(&exists)
	if err != nil || exists {
		return err
	}
	_, err = db.Exec(`ALTER TABLE operation_audit_events ADD INDEX audit_observe_time(created_at,id), ALGORITHM=INPLACE, LOCK=NONE`)
	var mysqlError *mysql.MySQLError
	if errors.As(err, &mysqlError) && mysqlError.Number == 1061 {
		return nil // Another API replica completed the additive change.
	}
	return err
}

type RuntimeMetrics struct {
	Invocations map[string]map[string]int `json:"skill_invocations"`
	HTTPP95MS   *int64                    `json:"http_p95_ms"`
	HTTPCount   int                       `json:"http_completed"`
	Pending     int                       `json:"grade_queue_depth"`
	Limited     bool                      `json:"sample_limited"`
}

// Metrics reads bounded aggregate inputs; raw payload fields and actor IDs never leave the database.
func (s *Store) Metrics(ctx context.Context) (RuntimeMetrics, error) {
	const maxRows = 20000
	out := RuntimeMetrics{Invocations: map[string]map[string]int{
		"solve-guide": {}, "grade-homework": {}, "mistake-explanation": {},
	}}
	for _, counts := range out.Invocations {
		counts["succeeded"], counts["failed"], counts["cancelled"] = 0, 0, 0
	}
	rows, err := s.DB.QueryContext(ctx, `SELECT action, result, skill_id,
		COALESCE(CAST(payload->>'$.duration_ms' AS UNSIGNED),0),
		COALESCE(CAST(payload->>'$.model.calls' AS UNSIGNED),0),
		TIMESTAMPADD(MICROSECOND,COALESCE(CAST(payload->>'$.duration_ms' AS UNSIGNED),0)*1000,created_at)
			>= UTC_TIMESTAMP(6)-INTERVAL 5 MINUTE
		FROM operation_audit_events WHERE created_at>=UTC_TIMESTAMP(6)-INTERVAL 8 MINUTE
		AND result<>'started' ORDER BY created_at DESC,id DESC LIMIT ?`, maxRows+1)
	if err != nil {
		return out, err
	}
	defer rows.Close()
	var durations []int64
	count := 0
	for rows.Next() {
		var action, result, skill string
		var duration int64
		var calls int
		var recent bool
		if err := rows.Scan(&action, &result, &skill, &duration, &calls, &recent); err != nil {
			return out, err
		}
		count++
		if count > maxRows {
			out.Limited = true
			break
		}
		if !recent {
			continue
		}
		if strings.Contains(action, " /api/") && result != "cancelled" {
			durations = append(durations, duration)
		}
		if tag := skillTag(action, skill, calls); tag != "" {
			if action == "grading.verdict" && result == "pending" {
				result = "failed" // Failed model attempt scheduled for retry.
			}
			if _, ok := out.Invocations[tag][result]; ok {
				out.Invocations[tag][result]++
			}
		}
	}
	if err := rows.Err(); err != nil {
		return out, err
	}
	rows.Close()
	out.HTTPCount = len(durations)
	out.HTTPP95MS = nearestP95(durations)
	err = s.DB.QueryRowContext(ctx, `SELECT COUNT(*) FROM grade_tasks WHERE status='pending'`).Scan(&out.Pending)
	return out, err
}

func nearestP95(values []int64) *int64 {
	if len(values) == 0 {
		return nil
	}
	sort.Slice(values, func(i, j int) bool { return values[i] < values[j] })
	value := values[(95*len(values)+99)/100-1]
	return &value
}

func skillTag(action, skill string, calls int) string {
	switch {
	case action == "grading.verdict":
		return "grade-homework"
	case calls == 0:
		return ""
	case action == "POST /api/submissions/{id}/explanation" && strings.HasPrefix(skill, "mistake-explanation-"):
		return "mistake-explanation"
	case action == "POST /api/walkthroughs/{id}/turns" && strings.HasPrefix(skill, "walkthrough-"):
		return "solve-guide"
	default:
		return ""
	}
}
