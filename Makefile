PY ?= python

test:
	$(PY) -m ruff check survival tests scripts
	$(PY) -m mypy
	$(PY) -m pytest -q

.PHONY: test
