# Written by npm ci, so the tools are installed again only when the lock file changes.
NODE_TOOLS := node_modules/.package-lock.json

.PHONY: install run test browser lint format check
.DEFAULT_GOAL := check

install: ## Install the checking tools
	uv sync
	npm ci

run: ## Run the game at http://localhost:8080
	uv run python prototype/server.py

test: ## Run all tests (Python and JavaScript)
	uv run pytest -q
	node --test tests/*.test.mjs

browser: $(NODE_TOOLS) ## Play the game in real browsers. BROWSER=webkit runs only one
	python3 scripts/bundle.py
	npx playwright test $(if $(BROWSER),--project=$(BROWSER))

lint: $(NODE_TOOLS) ## Check style, common mistakes and security without changing files
	uv run ruff check .
	uv run ruff format --check .
	uv run shellcheck scripts/*.sh run-*.sh
	uv run actionlint
	npx eslint .

format: $(NODE_TOOLS) ## Fix style
	uv run ruff check --fix .
	uv run ruff format .
	npx eslint --fix .

check: lint test ## Everything except the browser tests

$(NODE_TOOLS): package-lock.json
	npm ci
