.PHONY: help install install-dev test lint format typecheck run dbt-build dbt-docs seed clean docker-up docker-down

help:
	@echo "Available targets:"
	@echo "  install        Install production dependencies"
	@echo "  install-dev    Install all dependencies including dev tools"
	@echo "  test           Run tests with coverage"
	@echo "  lint           Run ruff linter"
	@echo "  format         Format code with ruff"
	@echo "  typecheck      Run mypy type checking"
	@echo "  run            Start MCP servers"
	@echo "  dbt-build      Build dbt models"
	@echo "  dbt-docs       Generate and serve dbt documentation"
	@echo "  seed           Load seed data into database"
	@echo "  clean          Remove generated files"
	@echo "  docker-up      Start Docker services"
	@echo "  docker-down    Stop Docker services"

install:
	pip install -e .

install-dev:
	pip install -e ".[dev,dbt,quality]"

test:
	pytest

lint:
	ruff check .

format:
	ruff format .
	ruff check --fix .

typecheck:
	mypy packages/ mcp_servers/ pipelines/ scripts/

run:
	@echo "Starting MCP servers..."
	python -m mcp_servers.employee &
	python -m mcp_servers.finance &
	python -m mcp_servers.analytics &
	@echo "All MCP servers started"

dbt-build:
	cd models && dbt deps && dbt build --profiles-dir .

dbt-docs:
	cd models && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .

seed:
	python scripts/seed_database.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov/ .coverage build/ dist/
	cd models && rm -rf target/ logs/ dbt_packages/ 2>/dev/null || true

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down
