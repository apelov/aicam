# AI contribution recording (AICAM v0.1.0)

This research project follows AICAM v0.1.0 (AI Contribution Attribution Methodology).

After completing a substantive research task, record the contribution, its category, your runtime and exact model if actually known, a brief description of what changed, what originated from the human or other agents, relevant output/evidence references, and any uncertainty. Distinguish originating, extending, implementing, executing, reviewing and drafting. Do not record routine grammar correction, formatting or other mechanical assistance. Preserve upstream attribution; do not claim another contributor's ideas as your own. Do not invent model versions, evidence or final credit percentages. Create a pending proposal, not an approved contribution. Avoid recording sensitive prompts or unpublished results unnecessarily. The human researchers decide whether and how to attribute retained contributions.

## How to record

- **Coding agents:** write one new file per proposal to `.aicam/proposals/<proposal_id>.json`. Never edit `.aicam/manifest.json` and never overwrite an existing proposal file.
- **Chat assistants:** return the JSON below as text; the researcher saves it as a file.
- Use a unique `proposal_id` made of letters, digits, `.`, `_` and `-` (max 64 characters), for example `P-<your-id>-<YYYYMMDD>-<short-random>`.
- `activity` is one of: `conceptualization`, `methodology`, `implementation`, `experimentation`, `analysis`, `criticism`, `writing`, `visualization`.
- `roles` uses: `originated`, `extended`, `implemented`, `executed`, `reviewed`, `drafted`.
- Evidence `availability` is `public`, `restricted`, `private` or `unavailable`. Prefer references (file paths, commit IDs, run IDs) over raw content.
- Use `null` for anything you do not actually know (especially `model`). Never guess.
- A proposal cannot contain shares, weights, reviews or approvals; the tool rejects them.

## Example proposal

```json
{
  "spec_version": "0.1.0",
  "proposal_id": "P-claude-20261211-a7f3",
  "activity": "implementation",
  "contributor": {
    "id": "claude",
    "type": "ai",
    "label": "Claude",
    "runtime": "Claude Code",
    "provider": "Anthropic",
    "model": null
  },
  "description": "Implemented the adaptive scheduler in src/scheduler.py following the design agreed with the authors.",
  "roles": ["implemented"],
  "origin_notes": "Algorithm design came from the human authors; this task translated it into code and tests.",
  "evidence": [
    {"kind": "file", "ref": "src/scheduler.py", "availability": "private"}
  ],
  "suggested_weight": 2,
  "uncertainty": "Part of the retry logic was adapted from an earlier human draft.",
  "status": "pending"
}
```
