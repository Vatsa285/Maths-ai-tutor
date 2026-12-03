PYTHON ?= python
.PHONY: run test lint eval scan
run:
	$(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port 8000
test:
	$(PYTHON) -m pytest -q
lint:
	$(PYTHON) -m ruff check .
eval:
	$(PYTHON) -m eval.run --mock
scan:
	$(PYTHON) tools/scan_secrets.py

