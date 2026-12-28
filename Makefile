PYTHON ?= python3
export PYTHONPATH := src

.PHONY: help install test validate lint demo check serve clean

help:
	@echo "Agency Runtime"
	@echo ""
	@echo "  make install   install the package in editable mode"
	@echo "  make test      run the test suite"
	@echo "  make validate  validate the corpus and the repository hygiene"
	@echo "  make lint      compile every source file"
	@echo "  make demo      run a full pipeline and write the package"
	@echo "  make check     lint, validate and test"
	@echo "  make serve     start the API and the dashboard"
	@echo "  make clean     remove the generated run packages"

install:
	$(PYTHON) -m pip install -e .

test:
	$(PYTHON) -m pytest

validate:
	$(PYTHON) scripts/validate-corpus.py
	$(PYTHON) scripts/check-language.py

lint:
	$(PYTHON) -m compileall -q src tests conftest.py

demo:
	$(PYTHON) scripts/demo.py

serve:
	$(PYTHON) -m agency_runtime serve

check: lint validate test

clean:
	rm -rf .agency-runtime
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
