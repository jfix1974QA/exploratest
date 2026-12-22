## What changed

<!-- Approaches, checks, targets, reports or app changes -->

## Why

<!-- Link the defect or issue -->

## Checklist

- [ ] `uv run ruff check` and `uv run mypy` pass
- [ ] `uv run pytest` passes, including the Demo Shop benchmark if the agent changed
- [ ] New checks have a test that shows them failing on a real problem and staying quiet without one
- [ ] Generated regression tests (`tests/regression/found/`) were reviewed
- [ ] No passwords, keys or personal data in the diff
