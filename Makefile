.PHONY: check
check:
	uv run ruff check src tests && uv run pytest -q -m "not live" tests
