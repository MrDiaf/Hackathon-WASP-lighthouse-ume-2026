.PHONY: docker-build docker-run docker-stop local-stop dev-stop backend-test

docker-build:
	docker-compose build

docker-run:
	docker-compose up

docker-stop: local-stop
	docker-compose down

local-stop:
	@if [ -f /tmp/ghost-test-catcher-backend.pid ]; then \
		kill "$$(cat /tmp/ghost-test-catcher-backend.pid)" 2>/dev/null || true; \
		rm -f /tmp/ghost-test-catcher-backend.pid; \
	fi
	@if [ -f /tmp/ghost-test-catcher-frontend.pid ]; then \
		kill "$$(cat /tmp/ghost-test-catcher-frontend.pid)" 2>/dev/null || true; \
		rm -f /tmp/ghost-test-catcher-frontend.pid; \
	fi

dev-stop: local-stop

backend-test:
	docker-compose run --rm backend pytest
