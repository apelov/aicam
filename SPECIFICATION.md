# AICAM — AI Contribution Attribution Methodology

**Version:** 0.1.0 (experimental)  
**Status:** Proposed specification. Not a standard of any standards body, not a validated measurement instrument, and not endorsed by any publisher.  
**Reference implementation:** the `aicam` Python package in this repository.

## 1. Purpose and conventions

AICAM describes how researchers estimate, record and disclose substantive AI contributions to a research publication. It produces two separate quantities:

1. **Activity shares:** for each research activity, the share of credit attributed to AI, to humans and to unknown provenance.
2. **AI mix:** how the attributed AI credit, summed over activities, divides among the AI systems involved.

AICAM does not measure the "fraction of a paper written by AI", does not detect AI text, does not establish originality or merit, and does not decide authorship.

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be interpreted as described in BCP 14 (RFC 2119, RFC 8174) when, and only when, they appear in all capitals.

This document is the source of truth. An implementation conforms only to the extent that it implements this document; divergences must be documented.

## 2. Terminology

- **Contributor:** a registered human or AI participant. Human contributors MAY be a team (`human-team`).
- **AI contributor:** one agent/runtime + model combination. Runtime, provider and model are recorded separately.
- **Unknown provenance:** credit that cannot be assigned to a human or an AI. Recorded under the reserved allocation key `unknown`, which is not a contributor.
- **Basis point (bp):** the storage unit for shares; 10,000 bp = 100 %.
- **Contribution unit (CU):** an identifiable output, decision, action or intellectual contribution that materially affects the reported research.
- **Manifest:** the canonical JSON working record (`.aicam/manifest.json` by default).
- **Proposal:** a pending CU suggested by an agent or person, in a separate JSON file.
- **Report:** the deterministic calculated summary of a manifest.
- **Statement:** the human-readable output (LaTeX, Markdown or text).

## 3. Activities and boundaries

### 3.1 Baseline activities

A conforming v0.1.0 record contains exactly these eight activities, each once. Each activity's distribution is independent of the others.

| ID | Label | Includes |
|---|---|---|
| `conceptualization` | Conceptualization | Research questions, hypotheses, novel ideas, central claims |
| `methodology` | Methodology | Algorithm design, architectures, experimental design, mathematical models |
| `implementation` | Implementation | Research code, simulations, experimental infrastructure |
| `experimentation` | Experimentation | Running experiments; acquiring measurements; operating instruments or simulations |
| `analysis` | Analysis & interpretation | Mathematical reasoning, statistical analysis, interpretation, conclusions |
| `criticism` | Scientific criticism | Flaw detection, counterexamples, challenges and corrective reasoning that influenced the work |
| `writing` | Manuscript writing | Substantive drafting, argument development, substantive rewriting and synthesis |
| `visualization` | Visualization | Substantive figures, diagrams and visual representations |

Literature review and data collection/curation have no category of their own. Classify them by outcome (e.g. hypothesis formation, method selection, experimentation, analysis or writing) and say so in the rationale. This is a known limitation under pilot evaluation. Extension data MAY be stored under `extensions` and MUST NOT affect baseline calculations.

### 3.2 What counts

Excluded: spelling, grammar-only edits, formatting, reference formatting, routine translation that does not change scientific meaning, LaTeX syntax fixes and other mechanical assistance. Included: substantive translation or reformulation, argument development, literature synthesis, interpretation.

Credit goes to the activity actually performed. AI-written code is `implementation`; experiments later run by a human with that code are not AI experimentation. An agent that selects, launches, monitors or adapts runs MAY receive `experimentation` credit. Ordinary software or deterministic scripts receive no credit.

Count contributions retained in, or materially influencing, the final work. Exclude unused suggestions and abandoned outputs, unless an abandoned attempt produced an identifiable consequential insight (credit the insight). The same unit MUST NOT be counted twice within an activity. Genuinely different roles (e.g. proposing a method and implementing it) MAY be counted in different activities with distinct descriptions.

## 4. Contributors

Each contributor has an `id`, a `type` (`human` or `ai`) and a `label`. AI contributors MUST also include `runtime`, `provider` and `model`, each a string or `null`.

- IDs match `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`. `unknown` is reserved and MUST NOT be a contributor ID.
- Missing details MUST be `null`. Models MUST NOT be inferred from the runtime brand.
- An agent and its underlying model are one contributor, never two.
- Two AI contributors with the same (runtime, provider, model) triple, where `null` values compare equal, are invalid unless both carry a non-empty `differentiation`.
- `ai-unspecified` is the conventional ID for credit known to be AI from an unidentified system. It MUST be registered as an `ai` contributor with `null` runtime, provider and model. It counts in the AI mix. `unknown` does not.
- Human contributors MUST NOT have `runtime`, `provider` or `model` fields (not even `null`). Outputs aggregate all humans as "Human". In a proposal, a human contributor's three fields MUST be `null`.
- An AI contributor that receives credit with `model: null` SHOULD carry `notes` explaining why. For final output this is required.

## 5. Records

JSON (UTF-8) is the canonical format; schemas use JSON Schema Draft 2020-12 and are shipped in `src/aicam/resources/schemas/`. Schemas describe shape. Sections 5–8 define the cross-record and arithmetic rules. Implementations MUST reject:

- duplicate object keys (a parser MUST NOT keep the last value silently);
- non-integer numbers anywhere in a manifest or proposal (`1.0` included), and integers outside ±(2^53 − 1);
- control characters (U+0000–U+0008, U+000B–U+001F, U+007F–U+009F) and unpaired surrogates in any string; tab and newline are allowed in free text;
- strings that match a pattern only because of a trailing newline. Patterns use ECMA-262 semantics, where a final `$` matches only at the end of input;
- booleans where numbers are expected;
- unsupported `spec_version` values. Calculation MUST NOT be attempted for unsupported versions;
- unknown fields.

### 5.1 Manifest

Required members: `spec_version`, `project` (`title`, optional `id`), `scope`, `documentation_level` (`null`, `AICAM-1`, `AICAM-2`, `AICAM-3`), `publication_state` (`draft` or `final`), `contributors`, `reporting`, `activities`, `approval`, `limitations` (list of strings).

Optional members: `coverage_note`, `ai_lead` (`contributor`, `rationale`), `statement_reference`, `extensions`.

`reporting.rounding_increment_pp` is 5 (default) or 1. `reporting.activity_weights` MUST be `"equal"` in v0.1.0.

### 5.2 Activities

Every activity has `id`, `status` and optional `units`.

- `applicable`: requires `mode`, `method` and `denominator` (what the shares are shares of).
- `not_applicable`: the activity was not part of the reported research. Requires `rationale`. No `mode`, `method`, allocation or accepted units. Excluded from aggregates.
- `not_assessed`: the activity may apply but was not assessed. Requires `rationale`. No `mode`, `method`, allocation or accepted units. Excluded from aggregates and disclosed as incomplete coverage.

An all-human activity is 0 % AI, not N/A. An all-unknown activity is 100 % unknown, not Not assessed.

Modes of an applicable activity:

- **`estimate`:** a reviewed `allocation_bp` vector entered directly. `method` is `judgment` or `measured`. Accepted units are not allowed.
- **`units`:** the allocation is derived from accepted units (§6.1). `method` is `equal` (every weight 1), `importance` (weights 1 = minor, 2 = substantial, 5 = fundamental, judged by scientific relevance rather than effort) or `measured` (positive integer weights in a declared measurable denominator such as runs or retained words). `allocation_bp` MUST NOT be present. Weighting methods MUST NOT be mixed within an activity. A units-mode activity with no accepted unit is reported as Not assessed. This is allowed only in drafts.

`pending` and `excluded` units MAY exist in an activity of any status or mode. They never enter calculations. Accepted units are allowed only in an applicable activity in units mode.

### 5.3 Allocations

An allocation maps registered contributor IDs and `unknown` to integers from 0 to 10,000. The values MUST sum to exactly 10,000. Omitted contributors mean zero. Joint work is a fractional allocation, not a separate contributor type. Unresolved attribution is allocated to `unknown`, not forced into human or AI credit. Low confidence is not unknown provenance; record it in rationales and notes. Statistical confidence intervals MUST NOT be invented.

Basis points are exact storage, not a precision claim. For `judgment` estimates and `equal`/`importance` units, values SHOULD be multiples of 500 bp, or of 100 bp where finer judgment is defensible.

### 5.4 Contribution units

Required: `id` (unique across the manifest), `description`, `status` (`pending`, `accepted`, `excluded`).

- `accepted` requires `weight`, `allocation_bp` and, for final output, `review` (`status: "approved"`, `reviewer` = a human contributor, `rationale`).
- `excluded` requires `exclusion_reason`.
- Optional: `timestamp`, `suggested_weight` (a proposer's suggestion, never used in calculation), `roles` (`originated`, `extended`, `implemented`, `executed`, `reviewed`, `drafted`), `relations` (`derived_from` or `related_to` another unit; self-links and `derived_from` cycles are invalid), `output_ref`, `evidence`, `proposed_by`, `origin_notes`, `notes`, `proposal_sha256`.

Evidence entries have `kind` (`file`, `commit`, `artifact`, `conversation`, `doi`, `url`, `run`, `private_ref`, `other`), `ref`, `availability` (`public`, `restricted`, `private`, `unavailable`) and optional `sha256` and `selector`. An evidence reference is not proof that the content was inspected.

### 5.5 Proposals

A proposal (`proposal.schema.json`) carries `spec_version`, `proposal_id`, `activity`, `contributor` (`id`, `type`, `label`, `runtime`, `provider`, `model`, with unknowns as `null`), `description`, `roles`, `origin_notes`, `evidence`, optional `suggested_weight`, `uncertainty`, `timestamp`, `output_ref`, and `status: "pending"`. It MUST NOT contain allocations, weights, reviews or approvals; unknown fields are rejected.

Import rules:
- Proposals become pending units with `id = proposal_id` in the named activity, whatever that activity's status or mode. Import never changes an activity's configuration.
- Re-importing an identical proposal (same RFC 8785 hash) is a no-op. A different proposal with an existing unit ID MUST fail.
- An unregistered contributor is registered from the proposal. A registered contributor whose type, runtime, provider or model differs MUST fail until reconciled.
- If any proposal in a batch is invalid, nothing is imported.

## 6. Calculation

All intermediate arithmetic MUST be exact (rational numbers). Rounding happens only for display.

### 6.1 Activity shares

For an assessed activity `r`, with accepted units `i`, weights `w[i]` and allocations `b[i,j]`:

```text
B[r,j] = sum_i(w[i] * b[i,j]) / sum_i(w[i])      (units mode)
B[r,j] = allocation_bp[j]                         (estimate mode)
A[r] = sum over AI contributors j of B[r,j]
H[r] = sum over human contributors j of B[r,j]
U[r] = B[r,unknown]
A[r] + H[r] + U[r] = 10000
```

`A[r]` is the AI share of the whole assessed activity. Unknown provenance MUST NOT be renormalized away: 30 % AI and 20 % unknown is reported as 30 % AI, not 37.5 %.

### 6.2 AI mix

Over assessed activities `r`, with activity weights `lambda[r]` (all 1 in v0.1.0):

```text
M[j] = 10000 * sum_r(lambda[r] * B[r,j]) / sum_r(lambda[r] * A[r])     for each AI contributor j
```

The mix is a share of attributed AI credit only. It is not a share of the paper, and it excludes unknown provenance. If no activity is assessed, output "No assessed activities". If the denominator is zero, output "No attributed AI contribution". Percentages MUST NOT be fabricated in either case. Entries are sorted by exact share, descending, then by contributor ID.

Activities enter the mix in proportion to their AI share. AI-heavy operational activities therefore dominate it, and the largest mix share MUST NOT be presented as intellectual leadership or authorship. A lead AI contributor MAY be designated only explicitly (`ai_lead`, with rationale), never inferred from percentages.

### 6.3 Display rounding

Displayed values are multiples of the rounding increment (5 pp by default; 1 pp SHOULD be used only when every assessed activity uses a measured denominator). Each partition is rounded with deterministic largest-remainder rounding so that it sums exactly to its total:

1. Divide each exact percentage by the increment, take floors, and hand the remaining increments to the largest fractional remainders.
2. Equal remainders are broken in a fixed order: AI, human, unknown for activity partitions; contributor ID ascending for the AI mix and per-activity breakdowns.
3. The per-activity breakdown by AI system splits the *displayed* AI share, so that its parts add up to it.

A positive exact share displayed as zero is shown as `0%*`, with the legend "positive share below reporting resolution; displayed as zero after rounding". Exact zero is never marked. This applies to AI, human, unknown and mix values. Rounding is not a confidence measure.

## 7. Review and approval

### 7.1 Human review

Agents MAY propose units, descriptions, sources and suggested weights. They MUST NOT approve units or set final credit. Humans resolve overlap, inherited contributions, weights and allocations.

### 7.2 Approval

`approval` is either exactly `{"status": "pending"}` or `{"status": "approved", "reviewers": [human IDs], "date": "YYYY-MM-DD" (a valid calendar date), "attestations": {"coauthor_review": true, "human_responsibility": true}, "manifest_sha256": "<hex>"}`.

`manifest_sha256` is the lowercase hexadecimal SHA-256 of the UTF-8 bytes of the manifest canonicalized with RFC 8785 (JSON Canonicalization Scheme), after removing the top-level members `approval` and `publication_state`.

Consequences:
- Switching an approved record between draft and final does not invalidate the approval.
- Any other change, including an editorial fix, makes the approval stale. This is deliberately conservative: software cannot tell editorial changes from substantive ones.

Approval is a human attestation recorded in a file. It is not a cryptographic signature, and software cannot verify who approved.

## 8. Documentation levels and final eligibility

### 8.1 Levels

| Level | Label | Structural prerequisites checked by software |
|---|---|---|
| AICAM-1 | estimated | Declared denominators and methods; non-empty `limitations`; human approval. `not_assessed` activities allowed with a `coverage_note`. |
| AICAM-2 | documented | AICAM-1, plus no `not_assessed` activity, units mode for every applicable activity, a human review on every accepted unit, and at least one evidence entry per accepted unit. A unit whose evidence is all `unavailable` MUST allocate all 10,000 bp to `unknown`. Missing evidence is never a valid reason to exclude a retained contribution, because that would shrink the denominator. |
| AICAM-3 | audit-ready (declared) | Reserved. Not claimable in v0.1.0; validators MUST reject it. A future version will require a fixed evidence snapshot, a description of independent reviewer access and an attestation of auditability. |

Levels describe documentation, not scientific quality or AI autonomy. Software checks declarations, not the truth, completeness or accessibility of evidence.

### 8.2 Final eligibility

A record is eligible for final output only when all of the following hold:
- `publication_state` is `final` and a level (AICAM-1 or AICAM-2) is declared;
- the approval matches the current revision;
- no unit is pending;
- every accepted unit has a review;
- every applicable units-mode activity has an accepted unit;
- not-assessed activities are disclosed in `coverage_note`;
- AI contributors with credit and no model identifier have `notes`;
- the declared level's prerequisites are met.

Anything else is a draft and MUST be visibly labelled DRAFT.

## 9. Report

The report (`report.schema.json`) is deterministic: stable key order, no timestamps unless they are in the input, and the same output for the same manifest and implementation version. It contains:

- the specification and implementation versions, `status_label` (FINAL or DRAFT), scope, level, publication state and manifest hash;
- the approval status (`approved`, `stale` or `pending`) with the reviewer count, date and attestations;
- rounding and weighting configuration, coverage counts, and the AI contributors;
- for every activity: status, mode, method, denominator, unit counts (including accepted units whose evidence is all `unavailable`), evidence counts by availability with public references only, exact shares as basis-point fraction strings (e.g. `"80000/19"`), and displayed shares with `positive_rounded_to_zero` flags, including the per-AI-system breakdown;
- the AI mix with exact and displayed shares, its denominator, state and caveats;
- the designated AI lead, limitations, statement reference and validation warnings.

The default report is publication-safe. Humans are aggregated, and `private` and `restricted` evidence appears only as counts. It is a summary, not the audit record, and MUST NOT claim public auditability.

## 10. Statement output

Statements MUST show:
- the version and the level, or DRAFT;
- explicit AI, Human and Unknown columns, with N/A and Not assessed distinguished;
- the AI mix with its caveats next to it (attributed AI credit only; computed from unrounded values; excludes unknown provenance where present; coverage incomplete where relevant);
- the method summary, rounding resolution, activity weighting and the routine-assistance exclusion;
- the coverage note, limitations and the statement that human authors retain scientific responsibility.

AI systems are listed as contribution credit, not authorship. Text and Markdown outputs also include the per-activity breakdown by AI system.

The generated LaTeX MUST work with `\input` and no packages. It MUST escape all user text (backslash as `\textbackslash{}`, `{ } $ & # % _` with a preceding backslash, `^` as `\textasciicircum{}`, `~` as `\textasciitilde{}`, `< > |` as text commands) and never pass raw TeX through. It uses no shell escape, no external graphics and no forced float placement, and it can break across columns and pages. The optional `aicam.sty` provides the same layout for hand-written statements.

AI names MUST NOT be placed in `\author{}` by default. AICAM does not determine authorship eligibility or publication compliance, and complements rather than replaces venue-required AI disclosures.

## 11. Privacy and security

- Process locally and collect the minimum necessary data. Prefer references and summaries to raw prompts.
- Never publish manifests or evidence automatically. Keep public outputs separate from internal records.
- Treat imported JSON, labels, links and logs as untrusted data. Never follow evidence URLs automatically, never fetch schema references, and never execute imported text.
- Hashes identify revisions; they do not prove truth, completeness or authorship. Low-entropy content may be guessable from a hash. Git history can be rewritten.

See `docs/privacy.md` for the threat model.

## 12. Conformance

- A **valid record** satisfies §3–§7 under draft rules.
- A **final-eligible record** also satisfies §8.2.
- **Human claims** (allocations, weights, approvals, levels) are attestations.
- **Software checks** cover structure, arithmetic and declared prerequisites only.

A conforming calculator reproduces §6 exactly and the display values of §6.3 for the same input. The shipped examples and their `expected-report.json` files are conformance fixtures.

## 13. Limitations

AICAM records judgments. Its weights (1/2/5 importance, equal activity weights) and its 5 pp resolution are normative choices that have not been validated empirically. Granularity (how work is split into units) affects results. Self-reporting is open to retrospective bias, motivated reporting and disagreement between co-authors. See `docs/attribution-guide.md` and `docs/pilot-protocol.md`.

## 14. Relationship to existing work

CRediT (Contributor Roles Taxonomy, <https://credit.niso.org/>) is a qualitative taxonomy of contributor roles. AICAM is a proposed quantitative, AI-aware complement. It is not a replacement for CRediT or an official extension of it. AICAM makes no claim of novelty, completeness of literature coverage or compliance with any publisher policy.

## 15. Versioning and migration

`spec_version` uses semantic versioning. Implementations MUST reject versions they do not support rather than assume compatibility. A future version that changes calculations or required fields will document a migration from 0.1.0. Records are never silently upgraded.
