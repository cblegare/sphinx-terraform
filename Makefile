# Development tasks, running in the current environment.
#
# Run `make help` to list the available targets.

PYTHON ?= python
PIP_INSTALL ?= uv pip install
BUILD_DIR := build/sphinx

SPHINX_APIDOC := $(PYTHON) -m sphinx.ext.apidoc -o docs/apidoc --force \
	--no-toc --separate --module-first sphinxcontrib_terraform
# Usage: $(call sphinx_build,<builder>)
sphinx_build = $(PYTHON) -m sphinx -b $(1) -d $(BUILD_DIR)/doctrees/$(1) \
	-E -n -W --keep-going -T docs $(BUILD_DIR)/$(1)
COVERAGE_RUN := $(PYTHON) -m coverage run --context

.DEFAULT_GOAL := help

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

.PHONY: install
install: ## Install the package and all development tools
	$(PIP_INSTALL) -e ".[dev]"

.PHONY: build
build: ## Build sdist and wheel, and check them with twine
	$(PYTHON) -m build
	$(PYTHON) -m twine check --strict dist/*

.PHONY: format
format: ## Format code and sort imports with ruff
	$(PYTHON) -m ruff check --select I --fix .
	$(PYTHON) -m ruff format .

.PHONY: lint
lint: ## Check formatting, imports, style and docstrings with ruff
	$(PYTHON) -m ruff format --check --diff .
	$(PYTHON) -m ruff check .

.PHONY: typing
typing: ## Type check with ty
	$(PYTHON) -m ty check sphinxcontrib_terraform

.PHONY: pytest
pytest: ## Run unit tests with coverage
	$(COVERAGE_RUN)=pytest -m pytest -vv --doctest-modules sphinxcontrib_terraform test

.PHONY: check
check: lint pytest typing build ## Run lint, tests, typing and package build

.PHONY: coverage
coverage: ## Combine coverage data and report (xml, html, terminal)
	$(PYTHON) -m coverage combine
	$(PYTHON) -m coverage xml
	$(PYTHON) -m coverage html
	$(PYTHON) -m coverage report

.PHONY: html
html: ## Build the HTML documentation
	$(SPHINX_APIDOC)
	$(call sphinx_build,html)

.PHONY: man
man: ## Build the documentation as a manual page
	$(SPHINX_APIDOC)
	$(call sphinx_build,man)

.PHONY: text
text: ## Build the documentation as plain text
	$(SPHINX_APIDOC)
	$(call sphinx_build,text)

.PHONY: clean
clean: ## Remove build artifacts and generated reports
	rm -rf build dist .pytest_cache .ruff_cache *.egg-info
