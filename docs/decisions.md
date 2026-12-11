# Decisions and open questions

This log records implementation decisions for AICAM v0.1.0 and where they depart from `AIC_IMPLEMENTATION_BRIEF.md` (revision 2). Items marked **Open** need a maintainer decision.

## Decisions

1. **Name.** AI Contribution Attribution Methodology (AICAM), chosen by the maintainer on 2026-12-11 to avoid a clash with the Akaike Information Criterion. The internal project identifier is `AI_Contribution_Attribution_Methodology_514`. No other name conflicts were checked.
2. **Single source for packaged resources.** Schemas and the agent instructions live in `src/aicam/resources/` (installed with the package). `templates/AGENTS.md` and `templates/blank-manifest.json` are copies for people not using the software. `tests/test_cli.py` fails if they drift. There is no top-level `schemas/` directory, so that only one copy exists.
3. **Report built first, then rendered.** Every statement format is rendered from the publication-safe report through one shared statement model (`render.statement`), so text, Markdown and LaTeX cannot diverge in content. `aicam.sty` reproduces the generated layout, and a test checks the shared layout tokens.
4. **LaTeX layout.** The first version used an `\fbox` with a `tabular`. That formed one unbreakable block and produced overfull boxes in acmart's two-column layout. Rows are now ordinary lines between horizontal rules, with shrinkable spacing, so the statement can split across columns and pages. The page uses no packages, `\input`s cleanly, and was compiled with pdfLaTeX, LuaLaTeX and XeLaTeX.
5. **Overfull-box checks.** Compile tests fail on `Overfull \hbox`, which would mean the statement is wider than the column. They do not fail on `Overfull \vbox ... while \output is active`. acmart produces that warning during last-page column balancing even for plain text lines; I reproduced it with no AICAM content.
6. **Empty units-mode activities.** An applicable activity in units mode with no accepted unit is valid in a draft and reported as Not assessed. For final output it is an error. Without this, an activity could not be configured before its units had been reviewed.
7. **Approval command.** `aicam approve` takes the reviewers, the date and both attestations explicitly; there is no default date, so output stays deterministic and nothing is attested implicitly. `--level` and `--final` set the declared level and publication state in the same step. With `--final`, the approval is refused unless the result is final-eligible.
8. **Review records on exclusion.** `aicam review --exclude` also records the reviewer, so every human decision has an author.
9. **Public report contents.** Human contributors are aggregated. Reviewer identities appear only as a count. `private` and `restricted` evidence appears only as counts per activity. No `--include-private` mode is implemented.
10. **Exact values in the report** are basis-point fractions in lowest terms as strings (`"80000/19"`).
11. **Per-activity breakdown by AI system** rounds the *displayed* AI share among systems, with largest remainder and ID tie-break, so the parts sum to the displayed AI value.
12. **Validation warnings** (not errors) cover allocation values that are not multiples of 100 bp under judgment-based methods, and 1 pp resolution without measured denominators.
13. **Proposal identity check** compares type, runtime, provider and model. Label differences are cosmetic and are not treated as conflicts.
14. **Strict numbers.** Any non-integer JSON number in a manifest or proposal is rejected (including `1.0`, which JSON Schema would accept as an integer). This keeps RFC 8785 canonicalization integer-only.
15. **TeX escaping** additionally maps `< > |` to text commands and `-` to `-{}`, so user text cannot form en/em-dash ligatures or OT1 glyph substitutions.
16. **License** (maintainer decision, 2026-12-11): MIT for code, templates and examples; CC BY 4.0 for the specification and documentation (`LICENSE-DOCS.md`). The copyright holder is written as "The AICAM authors". Templates are under MIT so researchers can copy them freely.
17. **Independent adversarial review** (Gemini 4 Neon via agy, 2026-12-11, run on a disposable copy). All 9 reported defects were reproduced and fixed, each with a regression test in `tests/test_regressions.py`:
    - ID, date and hash patterns now use ECMA end-of-input semantics, so a trailing newline no longer passes;
    - control characters, unpaired surrogates and integers outside the safe range are rejected as validation errors instead of crashing later;
    - human proposals must have null runtime/provider/model;
    - the `0%*` legend now comes from report flags, so a label containing `*` cannot trigger or corrupt it;
    - `add --weight 0` is rejected; malformed manifests give clean errors;
    - AI contributors must include runtime/provider/model; pending approvals carry no other fields; dates must be real calendar dates; non-applicable activities cannot have mode/method;
    - the report counter was renamed to `accepted_without_available_evidence`, weights are listed in canonical order, and cycle detection is iterative.
    The reviewer also confirmed (and we keep documented) that pdfLaTeX cannot typeset non-Latin scripts.

## Open questions

- **Open: taxonomy.** Literature review and data curation are not baseline activities (see `docs/pilot-protocol.md`).
- **Open: weights.** The 1/2/5 importance scale, equal activity weights and the 5 pp default are untested choices.
- **Open: AI mix presentation.** Pilot whether readers misread the mix as leadership. Separate intellectual and operational mixes are in the backlog.
- **Open: approval scope.** The hash covers every member except `approval` and `publication_state`, so editorial fixes need reapproval. Revisit if this proves burdensome.
- **Open: AICAM-3.** Needs an evidence-bundle format before it can be claimed.
- **Open: Unicode.** pdfLaTeX handles Latin accented characters (tested: ü, Å, é). Other scripts need LuaLaTeX or XeLaTeX with suitable fonts. This is documented, not enforced.
- **Open: a hosted schema `$id`.** Schema IDs use the non-resolvable `aicam.invalid` domain until there is a public home.

## Backlog (not in v0.1.0)

Vendor-specific capture adapters, Git hooks, editor/Overleaf integration, MCP tools, interactive review, provider/model grouping views, custom activity weights, an ultra-compact 2–3 line statement, AICAM-3, persistent identifiers, signatures, PROV export, CRediT mapping, sensitivity analysis and inter-rater evaluation.
