.PHONY: help install data lint test test-integration figures paper all clean

UV ?= uv

help:  ## list the available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-17s %s\n", $$1, $$2}'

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

test-integration:  ## run only the end-to-end pipeline test
	MPLBACKEND=Agg $(UV) run pytest -m integration

figures:  ## run every experiment: results/ and paper/figures/ (needs make data)
	MPLBACKEND=Agg $(UV) run python -m seir_ward.experiments.run_all

paper:  ## compile paper/main.tex into paper/main.pdf
	cd paper && latexmk -pdf -interaction=nonstopmode main.tex

all: data figures paper  ## download the data, rebuild every result and figure, compile the paper

clean:  ## remove caches and LaTeX build files
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov
	cd paper && latexmk -C
