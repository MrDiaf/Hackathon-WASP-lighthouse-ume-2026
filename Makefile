.PHONY: docker-build docker-run docker-stop docker-refresh local-stop dev-stop backend-test

docker-build:
	docker-compose build

docker-run:
	docker-compose up --remove-orphans

docker-stop: local-stop
	docker-compose down --remove-orphans

docker-refresh: local-stop
	docker-compose down --volumes --remove-orphans
	docker-compose build
	docker-compose up --remove-orphans

local-stop:
	@if [ -f /tmp/ghost-test-catcher-backend.pid ]; then \
		pid="$$(cat /tmp/ghost-test-catcher-backend.pid)"; \
		kill -TERM "-$$pid" 2>/dev/null || kill "$$pid" 2>/dev/null || true; \
		rm -f /tmp/ghost-test-catcher-backend.pid; \
	fi
	@if [ -f /tmp/ghost-test-catcher-frontend.pid ]; then \
		pid="$$(cat /tmp/ghost-test-catcher-frontend.pid)"; \
		kill -TERM "-$$pid" 2>/dev/null || kill "$$pid" 2>/dev/null || true; \
		rm -f /tmp/ghost-test-catcher-frontend.pid; \
	fi

dev-stop: local-stop

backend-test:
	docker-compose run --rm backend pytest
