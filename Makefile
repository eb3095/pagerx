PYTHON ?= python3
VENV ?= .venv
PIP = $(VENV)/bin/pip
PY = $(VENV)/bin/python
PACKAGE = pagerx

.PHONY: help venv dev-install install run format format-check test build publish uninstall deploy clean

help:
	@echo "PagerX development targets:"
	@echo "  make venv          Create virtualenv"
	@echo "  make dev-install   Editable install with dev deps"
	@echo "  make install       Install pagerx CLI into venv"
	@echo "  make run           Run from source via start.sh"
	@echo "  make format        Format code with black"
	@echo "  make format-check  Verify formatting (CI)"
	@echo "  make test          Run unit tests"
	@echo "  make build         Build sdist + wheel"
	@echo "  make publish       Upload dist/* to PyPI"
	@echo "  make uninstall     Remove pagerx from venv"
	@echo "  make deploy        Placeholder deploy target"
	@echo "  make clean         Remove build artifacts"

venv:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install -U pip

dev-install: venv
	$(PIP) install -e ".[dev]"

install: venv
	$(PIP) install -e .

run:
	./start.sh

format:
	$(PY) -m black $(PACKAGE) tests

format-check:
	$(PY) -m black --check $(PACKAGE) tests

test:
	$(PY) -m pytest tests/ -v

build: dev-install
	$(PY) -m build

publish: build
	$(PY) -m twine upload dist/*

uninstall:
	$(PIP) uninstall -y pagerx

deploy:
	@echo "No deployment step for pagerx"

clean:
	rm -rf build dist *.egg-info .pytest_cache
