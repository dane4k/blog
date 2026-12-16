.PHONY: test lint format check docs

test:
	python -m pytest

lint:
	python -m ruff check .

format:
	python -m ruff format .

check: lint test

docs:
	python -m scripts.generate_openapi
