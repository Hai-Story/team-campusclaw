.PHONY: dev check check-go check-coverage check-frontend check-security check-risks check-report prove-gate-red precheck image

dev:
	python3 scripts/dev_env.py
	docker compose --profile test up --build -d

check-go:
	docker run --rm -e GOMAXPROCS=2 -v "$(CURDIR)/backend:/src" -v campusclaw-team-gomod:/go/pkg/mod -v campusclaw-team-gocache:/root/.cache/go-build -w /src golang:1.27.4-alpine sh -c 'go vet ./... && go test ./... && go build -o /tmp/api ./cmd/server'
	docker run --rm -e GOMAXPROCS=2 -v "$(CURDIR)/mcp-server:/src" -v campusclaw-team-gomod:/go/pkg/mod -v campusclaw-team-gocache:/root/.cache/go-build -w /src golang:1.27.4-alpine sh -c 'go vet ./... && go test ./...'

check-coverage:
	python3 scripts/check_go_coverage.py

check-frontend:
	npm --prefix frontend run build
	node --experimental-strip-types --test frontend/tests/*.test.mjs

check: check-go check-coverage check-frontend check-report
	python3 -m unittest discover -s deploy/observe -q
	openspec validate --changes --strict
	python3 scripts/generate_openapi.py --check
	git diff --check
	python3 apitest/run_all.py --suite api

check-security:
	python3 scripts/check_security.py
	python3 apitest/run_all.py --suite security
	python3 apitest/security_precheck.py

check-risks:
	python3 apitest/check_risks.py

prove-gate-red:
	python3 scripts/prove_gate_red.py

check-report:
	python3 scripts/verify_report_evidence.py
	python3 -m unittest discover -s scripts -p 'test_verify_report_evidence.py' -q

image:
	APP_VERSION="$${APP_VERSION:-$$(git rev-parse HEAD)}" docker compose --profile observe build api web mcp-demo observe

precheck:
	python3 apitest/security_precheck.py
