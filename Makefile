PYTHON ?= python3
NODE ?= node
OUT ?= runs/local
RAW ?= work/raw

.PHONY: check proofs test components verify example package

check: test verify
	$(NODE) tests/models.cjs
	$(PYTHON) -m ruff check leviathan tests scripts verification

proofs:
	$(PYTHON) -B verification/certify.py
	$(PYTHON) -B verification/probe.py
	$(PYTHON) -B verification/retiming.py
	$(PYTHON) -B verification/masks.py
	$(PYTHON) -B verification/response.py
	$(PYTHON) -B verification/decision.py

test:
	$(PYTHON) -m pytest -q

components:
	$(NODE) tests/ui.mjs LEVIATHAN.html

verify:
	$(PYTHON) -m leviathan verify --proofs

example:
	$(PYTHON) -m leviathan run bench --out "$(OUT)" --raw "$(RAW)"
	$(PYTHON) -m leviathan verify bench --out "$(OUT)"

package:
	$(PYTHON) -m build
