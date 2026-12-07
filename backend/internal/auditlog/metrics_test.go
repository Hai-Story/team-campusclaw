package auditlog

import "testing"

func TestRuntimeMetricsUseFixedDimensionsAndNearestRank(t *testing.T) {
	values := make([]int64, 100)
	for i := range values {
		values[i] = int64(100 - i)
	}
	if p95 := nearestP95(values); p95 == nil || *p95 != 95 {
		t.Fatalf("nearest-rank p95 = %v", p95)
	}
	if nearestP95(nil) != nil {
		t.Fatal("missing measurements must not be shown as zero")
	}
	if skillTag("grading.verdict", "grading-verdict-v3", 0) != "grade-homework" ||
		skillTag("POST /api/walkthroughs/{id}/turns", "walkthrough-v1", 1) != "solve-guide" ||
		skillTag("POST /api/submissions/{id}/explanation", "mistake-explanation-v3", 1) != "mistake-explanation" ||
		skillTag("POST /api/submissions/{id}/explanation", "mistake-explanation-v3", 0) != "" ||
		skillTag("GET /api/me", "unregistered-skill", 1) != "" {
		t.Fatal("unexpected metric dimension")
	}
}
