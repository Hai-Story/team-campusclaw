package runtimehttp

import (
	"campusclaw/backend/internal/auditlog"
	"context"
	"database/sql"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	_ "github.com/go-sql-driver/mysql"
)

// team-runtime-foundation S8/S9: generated IDs ignore client values and survive SSE.
func TestRequestIDAndStreaming(t *testing.T) {
	handler := Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if ID(r.Context()) == "attacker-controlled" {
			t.Error("trusted external ID")
		}
		w.(http.Flusher).Flush()
		w.Write([]byte("stream"))
	}))
	ids := map[string]bool{}
	for i := 0; i < 2; i++ {
		req := httptest.NewRequest("GET", "/test?secret=hidden", nil)
		req.Header.Set("X-Request-ID", "attacker-controlled")
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, req)
		id := rec.Header().Get("X-Request-ID")
		if len(id) != 32 || ids[id] || !rec.Flushed {
			t.Fatal("invalid identity or missing flush")
		}
		ids[id] = true
	}
}

// S5/S6/S7: unavailable dependencies remain bounded and /live ignores dependencies.
func TestProbeTimeoutAndReadOnly(t *testing.T) {
	slow := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { <-r.Context().Done() }))
	defer slow.Close()
	mux := http.NewServeMux()
	Probes(mux, nil, "test", slow.URL, slow.URL)
	handler := Middleware(mux)
	start := time.Now()
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, httptest.NewRequest("GET", "/health", nil))
	if rec.Code != 503 || time.Since(start) > 3*time.Second {
		t.Fatal("probe unbounded or incorrect status")
	}
	var out map[string]any
	if json.Unmarshal(rec.Body.Bytes(), &out) != nil || out["request_id"] != rec.Header().Get("X-Request-ID") {
		t.Fatal("trace mismatch")
	}
	for _, tc := range []struct {
		method, path string
		want         int
	}{{"GET", "/live", 200}, {"GET", "/health?detail=full", 400}, {"POST", "/health", 405}} {
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, httptest.NewRequest(tc.method, tc.path, nil))
		if rec.Code != tc.want {
			t.Fatalf("%s: %d", tc.path, rec.Code)
		}
	}
}

// F1-S2: fail closed when the audit dependency is lost before a handler can write.
func TestAuditStorageUnavailable(t *testing.T) {
	db, err := sql.Open("mysql", "/")
	if err != nil {
		t.Fatal(err)
	}
	if err := db.Close(); err != nil {
		t.Fatal(err)
	}
	store := &auditlog.Store{DB: db}
	mux := http.NewServeMux()
	mux.HandleFunc("POST /api/probe-write", func(http.ResponseWriter, *http.Request) {
		t.Error("business handler reached without an audit reservation")
	})
	response := httptest.NewRecorder()
	Middleware(mux, store).ServeHTTP(response, httptest.NewRequest("POST", "/api/probe-write", nil))
	hasID := response.Header().Get("X-Request-ID") != ""
	if response.Code != http.StatusServiceUnavailable || !hasID {
		t.Fatalf("audit failure: status %d, request ID present %t", response.Code, hasID)
	}

	opsMux := http.NewServeMux()
	token := strings.Repeat("0", 64)
	OpsMetrics(opsMux, token, store)
	opsRequest := httptest.NewRequest("GET", "/internal/ops-metrics", nil)
	opsRequest.Header.Set("Authorization", "Bearer "+token)
	opsResponse := httptest.NewRecorder()
	opsMux.ServeHTTP(opsResponse, opsRequest)
	if opsResponse.Code != http.StatusServiceUnavailable || !strings.Contains(opsResponse.Body.String(), "指标暂时不可用") {
		t.Fatalf("unavailable metrics returned status %d with body %q", opsResponse.Code, opsResponse.Body.String())
	}
}

func TestPingStatusAndRedirect(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/redirect" {
			http.Redirect(w, r, "/ready", http.StatusFound)
			return
		}
		w.WriteHeader(http.StatusOK)
	}))
	defer server.Close()
	if !ping(context.Background(), server.URL+"/ready") || ping(context.Background(), server.URL+"/redirect") {
		t.Fatal("probe must use the configured endpoint without following a redirect")
	}
	if ping(context.Background(), "://invalid") {
		t.Fatal("probe accepted an invalid endpoint")
	}
}

func TestResponseKeepsFirstStatus(t *testing.T) {
	recorder := httptest.NewRecorder()
	wrapped := &response{ResponseWriter: recorder}
	if _, err := wrapped.Write([]byte("ok")); err != nil {
		t.Fatal(err)
	}
	wrapped.WriteHeader(http.StatusInternalServerError)
	if recorder.Code != http.StatusOK || wrapped.status != http.StatusOK || recorder.Body.String() != "ok" {
		t.Fatalf("implicit response status was overwritten: %d %d %q", recorder.Code, wrapped.status, recorder.Body.String())
	}
}
