# Written by npm ci, so the tools are installed again only when the lock file changes.
NODE_TOOLS := node_modules/.package-lock.json

.PHONY: install run test test-python test-deploy test-behaviour test-js browser lighthouse lint audit secrets format check
.DEFAULT_GOAL := check

install: ## Install the checking tools
	uv sync
	npm ci

run: ## Run the game at http://localhost:8080
	uv run python game/server.py

test: ## Run all tests (Python and JavaScript), at the same time because some of them mostly wait
	$(MAKE) -j4 test-python test-deploy test-behaviour test-js

test-python:
	uv run coverage run -m pytest -q --ignore tests/behaviour --ignore tests/test_deploy.py --ignore tests/test_deploy_worker.py
	uv run coverage report # fails under the limit in pyproject.toml

test-deploy:
	uv run pytest -q tests/test_deploy.py tests/test_deploy_worker.py

test-behaviour: ## Check only the behaviour scenarios
	uv run pytest -q tests/behaviour

test-js:
	node --test --experimental-test-coverage --test-coverage-include='cloudflare/*' \
	  --test-coverage-lines=88 --test-coverage-branches=88 tests/*.test.mjs

browser: $(NODE_TOOLS) ## Play the game in real browsers. BROWSER=webkit runs only one, PART=1/2 half of the tests
	python3 scripts/bundle.py
	npx playwright test $(if $(BROWSER),--project=$(BROWSER)) $(if $(PART),--shard=$(PART))

lighthouse: $(NODE_TOOLS) ## Check accessibility, size and speed with Lighthouse. Needs Chrome, or CHROME_PATH
	node tests/lighthouse.mjs pages # alone, because it also measures the speed
	$(MAKE) -k -j2 lighthouse-light lighthouse-dark

lighthouse-light lighthouse-dark: lighthouse-%:
	node tests/lighthouse.mjs $*

lint: $(NODE_TOOLS) ## Check style, types, pages, workflows and security without changing files
	uv run ruff check .
	uv run ruff format --check .
	uv run shellcheck scripts/*.sh run-*.sh
	uv run bandit -q -c pyproject.toml -r game scripts evals bureau -ll
	uv run mypy
	uv run actionlint
	uv run zizmor --offline --quiet .github/workflows
	npx eslint .
	npx html-validate game/*.html

audit: ## Look for known weaknesses in the packages that run on the Sprite, and in the tool that deploys the Worker
	uv export --quiet --frozen --no-dev --format requirements-txt | uvx pip-audit==2.10.1 --disable-pip --requirement /dev/stdin
	npm --prefix cloudflare audit --package-lock-only

secrets: ## Look for keys and passwords in this branch and its history. Needs Docker
	@# gitleaks also passes when it could not read anything, so that counts as a failure here
	@found=$$(docker run --rm -v "$$(git rev-parse --path-format=absolute --git-common-dir)":/repo.git:ro \
	  -v "$$PWD/.gitleaks.toml":/gitleaks.toml:ro \
	  zricethezav/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f \
	  git /repo.git --config /gitleaks.toml --log-opts="$$(git rev-parse HEAD)" --redact --verbose --no-banner --no-color 2>&1); \
	  failed=$$?; echo "$$found"; [ $$failed = 0 ] && echo "$$found" | grep -q ' [1-9][0-9]* commits scanned'

format: $(NODE_TOOLS) ## Fix style
	uv run ruff check --fix .
	uv run ruff format .
	npx eslint --fix .

check: lint test ## Everything except the browser tests

$(NODE_TOOLS): package-lock.json
	npm ci
