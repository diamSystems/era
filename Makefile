.PHONY: test examples docs-check install clean

test:            ## run the full test suite (builds and runs every example)
	python3 -m pytest -q

examples:        ## build every example into build/examples
	python3 scripts/build_examples.py

docs-check:      ## compile every complete code sample in docs/
	python3 scripts/check_doc_samples.py docs

install:         ## install erac into the current Python environment
	python3 -m pip install -e ".[dev]"

clean:
	rm -rf build dist *.egg-info .pytest_cache .coverage
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	find examples -name '*.c' -delete
