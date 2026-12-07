.PHONY: dev check check-go check-frontend check-security precheck image

dev:
	python3 scripts/dev_env.py
	docker compose --profile test up --build -d

check-go:
	docker run --rm -e GOMAXPROCS=2 -v "$(CURDIR)/backend:/src" -v campusclaw-team-gomod:/go/pkg/mod -v campusclaw-team-gocache:/root/.cache/go-build -w /src golang:1.27.4-alpine sh -c 'go vet ./... && go test ./... && go build -o /tmp/api ./cmd/server'
	docker run --rm -e GOMAXPROCS=2 -v "$(CURDIR)/mcp-server:/src" -v campusclaw-team-gomod:/go/pkg/mod -v campusclaw-team-gocache:/root/.cache/go-build -w /src golang:1.27.4-alpine sh -c 'go vet ./... && go test ./...'

check-frontend:
	npm --prefix frontend run build
	node --experimental-strip-types --test frontend/tests/*.test.mjs

check: check-go check-frontend
	python3 -m unittest discover -s deploy/observe -q
	openspec validate --changes --strict
	python3 scripts/generate_openapi.py --check
	git diff --check
	python3 apitest/run_all.py --suite api

check-security:
	python3 scripts/check_security.py
	python3 apitest/run_all.py --suite security
	python3 apitest/security_precheck.py

image:
	APP_VERSION="$${APP_VERSION:-$$(git rev-parse HEAD)}" docker compose --profile observe build api web mcp-demo observe

precheck:
	python3 apitest/security_precheck.py
