.PHONY: install run test lint format check
.DEFAULT_GOAL := check

install: ## Install the checking tools
	uv sync

run: ## Run the game at http://localhost:8080
	uv run python prototype/server.py

test: ## Run all tests (Python and JavaScript)
	uv run pytest -q
	node --test tests/game.test.mjs

lint: ## Check style without changing files
	uv run ruff check .
	uv run ruff format --check .

format: ## Fix style
	uv run ruff check --fix .
	uv run ruff format .

check: lint test ## Lint and all tests
