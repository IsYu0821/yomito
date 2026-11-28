.PHONY: install run test lint typecheck

install:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r requirements-dev.txt

run:
	.venv/bin/python -m app

test:
	.venv/bin/python -m pytest

lint:
	.venv/bin/python -m ruff check app tests
	.venv/bin/python -m ruff format --check app tests

typecheck:
	.venv/bin/python -m mypy app
