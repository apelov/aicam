# Edge cases (synthetic, draft)

`manifest.json` exercises rendering edge cases in one draft record:

- N/A and Not assessed activities (with a coverage note);
- an activity that is 100 % unknown provenance;
- 98 % human / 1 % AI / 1 % unknown, which displays as `0%*` at 5 pp resolution;
- seven AI contributors, a very long label, accented names and TeX special characters
  (including an attempted `\input` injection, which is printed literally).

The statements are generated with `aicam render --manifest examples/edge-cases/manifest.json --format text|latex|markdown`
and checked by `tests/test_render.py`. Invalid-input cases are covered by `tests/test_validation.py` and `tests/test_import.py`.
