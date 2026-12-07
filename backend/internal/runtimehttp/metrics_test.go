package runtimehttp

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestOpsMetricsBoundary(t *testing.T) {
	valid := strings.Repeat("0", 64)
	for _, test := range []struct {
		configured, authorization string
		want                      int
	}{
		{"", "", 404},
		{"short", "Bearer short", 404},
		{valid, "", 404},
		{valid, "Bearer wrong", 404},
		{valid, "Bearer " + valid, 400},
	} {
		mux := http.NewServeMux()
		OpsMetrics(mux, test.configured, nil)
		request := httptest.NewRequest("GET", "/internal/ops-metrics?user=123", nil)
		request.Header.Set("Authorization", test.authorization)
		response := httptest.NewRecorder()
		mux.ServeHTTP(response, request)
		if response.Code != test.want {
			t.Errorf("ops boundary status %d, want %d", response.Code, test.want)
		}
	}
}
