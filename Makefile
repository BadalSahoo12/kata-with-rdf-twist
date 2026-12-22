PYTHON_VERSION ?= 3.13

.PHONY: setup test test-python lint

setup:
	uv sync --python $(PYTHON_VERSION) --managed-python --all-groups --link-mode=copy

test: test-python

test-python: setup
	.venv/bin/python -m pytest -o pythonpath=python python/tests/ -v

lint:
	uvx ruff check python/
