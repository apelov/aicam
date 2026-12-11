# Contributing

- `SPECIFICATION.md` is the source of truth. A change to calculation, validation or output rules starts there, with a matching entry in `docs/decisions.md` and `CHANGELOG.md`.
- Keep the core dependency-light: standard library plus `jsonschema`. No network access, telemetry, model calls or shell execution in normal CLI operation.
- Use exact arithmetic (`fractions.Fraction`). Never use floating point in validation or rounding.
- Schemas and agent instructions live in `src/aicam/resources/`. If you change them, update the copies in `templates/` (a test checks they match).
- Regenerate the examples with `sh examples/build.sh` after any output change, and review the diff of `expected-report.json` and `statement.*`.
- Run `python -m pytest`. LaTeX tests are skipped automatically when an engine or document class is missing; say which ones ran.
- Examples must be clearly synthetic. Never add real research data, prompts or logs.
- By contributing, you agree that code, templates and examples are licensed under MIT (`LICENSE`) and that the specification and documentation are licensed under CC BY 4.0 (`LICENSE-DOCS.md`).
