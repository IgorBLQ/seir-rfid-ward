.PHONY: help install data lint test paper clean

UV ?= uv

help:  ## list the available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

install:  ## create the environment and install the git hooks
	$(UV) sync
	$(UV) run pre-commit install

data:  ## download the contact data into data/raw/ (once)
	$(UV) run python scripts/download_data.py

lint:  ## format check, lint and type-check
	$(UV) run ruff format --check .
	$(UV) run ruff check .
	$(UV) run mypy

test:  ## run all tests with coverage
	MPLBACKEND=Agg $(UV) run pytest --cov

paper:  ## compile paper/main.tex into paper/main.pdf
	cd paper && latexmk -pdf -interaction=nonstopmode main.tex

clean:  ## remove caches and LaTeX build files
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov
	cd paper && latexmk -C
