PYTHON ?= .venv/bin/python
PYTEST ?= $(PYTHON) -m pytest

.PHONY: help install install-dev run test coverage benchmark benchmark-comprehensive publish assets clean

help:
	@echo "AlgoMaze targets"
	@echo "  make install                 Create .venv and install runtime dependencies"
	@echo "  make install-dev             Install runtime and development dependencies"
	@echo "  make run                     Launch the desktop application"
	@echo "  make test                    Run the test suite"
	@echo "  make coverage                Run tests with a coverage report"
	@echo "  make benchmark               Run the quick benchmark and save results"
	@echo "  make benchmark-comprehensive Run the full benchmark (several minutes)"
	@echo "  make publish                 Copy the latest comprehensive run into docs and results"
	@echo "  make assets                  Regenerate screenshots, GIFs, and chart copies"
	@echo "  make clean                   Remove caches and partial experiment output"

install:
	python3 -m venv .venv
	.venv/bin/python -m pip install --upgrade pip
	.venv/bin/python -m pip install -r requirements.txt

install-dev: install
	.venv/bin/python -m pip install -r requirements-dev.txt

run:
	$(PYTHON) main.py

test:
	$(PYTEST)

coverage:
	$(PYTEST) --cov=algomaze --cov-report=term-missing

benchmark:
	$(PYTHON) experiments/run_benchmark.py --mode quick

benchmark-comprehensive:
	$(PYTHON) experiments/run_benchmark.py --mode comprehensive

publish:
	$(PYTHON) tools/publish_results.py

assets:
	$(PYTHON) tools/capture_assets.py

clean:
	rm -rf .pytest_cache .coverage htmlcov
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name .mypy_cache -prune -exec rm -rf {} +
	rm -rf results/exports results/smoke*
