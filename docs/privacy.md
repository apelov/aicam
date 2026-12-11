# Privacy, security and research integrity

## Defaults of the reference implementation

- Everything runs locally. There are no network calls, no telemetry, no model calls and no shell execution. Evidence URLs are never followed, and schema `$id`s are not fetched (they use the reserved `.invalid` domain).
- Nothing is published automatically. `aicam report` and `aicam render` produce **publication-safe** output:
  - human contributors are aggregated;
  - `private` and `restricted` evidence appears only as counts (references marked `public` are listed);
  - reviewer identities appear only as a count.
- The manifest is the internal record and may contain sensitive references. No private/internal export mode is implemented in v0.1.0.
- Commands that write: `init`, `contributor add`, `activity`, `add`, `import`, `review`, `approve`, and `report`/`render` when given `--output`. All writes are atomic (temporary file, then rename). Existing output files are not overwritten without `--force`. `aicam init` refuses to replace an existing manifest and never edits your own AGENTS.md or CLAUDE.md.
- Concurrent edits to the manifest are not coordinated. Let agents write separate proposal files and have one person run `aicam import`.

## Guidance for researchers

- Record references and short summaries, not raw prompts. Prompts can contain confidential, personal, patent-sensitive or embargoed material.
- If you use Git, decide deliberately whether `.aicam/` is tracked. Never commit secrets or raw interaction logs. Remember that history persists after deletion and can be rewritten, so Git history is not tamper-proof.
- A SHA-256 hash identifies a revision. It does not prove the content is true, complete or authored by anyone in particular. Short or predictable content can be guessed from its hash.
- An approval records that researchers say they reviewed the attribution. It is not a signature, and the software cannot verify who approved.
- Researchers remain responsible for verifying AI-generated material and results under their own methods and the policies that apply to them.

## Threats and mitigations

| Threat | Mitigation | Residual risk |
|---|---|---|
| Duplicate or recycled agent reports | Stable proposal IDs; idempotent import; content-hash conflict detection; human review of overlap | Semantic duplicates need human judgment |
| Agent self-credit inflation | Proposals cannot carry shares, weights, reviews or approvals; humans set credit | Humans may accept inflated descriptions |
| Retrospective bias | Prospective proposals, rationales, limitations field | Cannot be eliminated by software |
| Incomplete logs | `unavailable` evidence, `unknown` allocation, coverage notes | Missing work may go unrecorded |
| Co-author disagreement | Approval requires an explicit co-author review attestation | Disagreement resolution is not recorded structurally |
| Weighting manipulation | Fixed 1/2/5 scale; equal activity weights only in v0.1; methods shown in output | Unit granularity can still be gamed |
| Excluding unevidenced work to look better | AICAM-2 forbids it; such units must be allocated to unknown | Depends on honest reporting |
| False precision | Coarse display resolution; validator warns on fine-grained judgments | Readers may still over-read numbers |
| Provenance leakage | Publication-safe defaults; references instead of content | Public references may still reveal information |
| Malicious JSON | Strict parsing (duplicate keys, NaN), closed schemas, integer-only numbers | — |
| TeX injection | All user text escaped; no shell escape; tests compile hostile strings | Non-Latin scripts need LuaLaTeX/XeLaTeX |
| Stale approval | RFC 8785 revision hash; final output blocked when stale | The hash covers the manifest, not external evidence |
