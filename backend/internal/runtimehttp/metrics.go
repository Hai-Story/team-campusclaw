package runtimehttp

import (
	"campusclaw/backend/internal/auditlog"
	"context"
	"crypto/subtle"
	"encoding/json"
	"net/http"
	"regexp"
	"time"
)

var opsTokenPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)

// OpsMetrics is used by the internal collector; public Nginx never forwards this path.
func OpsMetrics(mux *http.ServeMux, token string, store *auditlog.Store) {
	if !opsTokenPattern.MatchString(token) {
		return
	}
	mux.HandleFunc("GET /internal/ops-metrics", func(w http.ResponseWriter, r *http.Request) {
		if subtle.ConstantTimeCompare([]byte(r.Header.Get("Authorization")), []byte("Bearer "+token)) != 1 {
			http.NotFound(w, r)
			return
		}
		if r.URL.RawQuery != "" {
			http.Error(w, "不接受查询参数", http.StatusBadRequest)
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 3*time.Second)
		defer cancel()
		metrics, err := store.Metrics(ctx)
		if err != nil {
			http.Error(w, "指标暂时不可用", http.StatusServiceUnavailable)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")
		_ = json.NewEncoder(w).Encode(metrics)
	})
}
