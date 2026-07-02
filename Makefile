.PHONY: install sample run test lint clean

install:
	pip install -e ".[dev]"

sample:
	python sample_data/generate_samples.py

run:
	./run.sh

test:
	pytest -v

lint:
	ruff check sonde_qaqc tests

clean:
	rm -rf output *.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
