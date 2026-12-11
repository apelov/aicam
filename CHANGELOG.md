# Changelog

## 0.1.0 (unreleased, experimental)

- Specification v0.1.0: eight baseline activities, basis-point allocations, estimate and unit modes, exact calculation, largest-remainder display rounding, AI mix, AICAM-1 and AICAM-2 levels (AICAM-3 reserved), RFC 8785 approval hash.
- Reference implementation `aicam`: `init`, `contributor`, `activity`, `add`, `import`, `review`, `approve`, `validate`, `report`, `render` (LaTeX, Markdown, text).
- JSON Schemas for manifests, proposals and reports.
- Manual workflow: contribution matrix, LaTeX template and `aicam.sty`.
- Licensing: MIT (code, templates, examples) and CC BY 4.0 (specification, documentation).
- Hardened validation and rendering after an independent adversarial review (see `docs/decisions.md`, item 17).
- Synthetic examples (estimated, documented, edge cases), researcher and attribution guides, privacy notes and a pilot protocol.
