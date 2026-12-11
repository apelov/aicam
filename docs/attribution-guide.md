# Attribution guide: examples, boundaries and limitations

This guide helps you make the judgment calls the specification leaves to people. The numbers you report are reviewed judgments, not measurements.

## Choosing a denominator

State what each activity's shares are shares *of*:

- **Judgment (estimate mode):** "retained scientific ideas, weighted by importance". Typical for AICAM-1.
- **Importance-weighted units:** each retained contribution gets weight 1 (minor), 2 (substantial) or 5 (fundamental). Judge scientific relevance, not effort or volume. Calibrate the scale together before splitting credit between agents.
- **Equal units:** every retained contribution counts the same. Simple, but sensitive to how finely the work is split into units.
- **Measured units:** a declared countable quantity such as runs, retained words or figures. State the counting rule and its source. Don't mix incompatible quantities, and don't count overlapping spans or runs twice.

Use one weighting method per activity.

## Worked boundary cases

| Situation | Attribution |
|---|---|
| Claude proposed the hypothesis; the authors reframed and tested it | `conceptualization`: split between Claude and the authors (e.g. 50/50 under a written rationale) |
| Codex wrote the simulator to the authors' design | `implementation`: mostly Codex. `methodology`: authors |
| The authors ran experiments using AI-written code | `experimentation`: human. The code is already credited under implementation |
| An agent chose parameter grid points and launched and monitored runs | `experimentation`: the agent, for those runs |
| An AI's critique found a flaw that changed the argument | `criticism`: AI credit, even if none of its wording remains |
| An abandoned AI prototype taught you nothing you kept | Exclude it, with a reason |
| An abandoned attempt exposed a key insight | Credit the insight in its activity, not the abandoned code |
| You know an AI drafted a paragraph but not which one | `ai-unspecified` |
| You can't tell whether a human or an AI originated a step | `unknown` |
| Literature search and synthesis | By outcome: a new hypothesis → conceptualization; a method choice → methodology; a related-work text → writing |
| Data collection or cleaning | Usually `experimentation` (acquiring data) or `analysis` (preparing it); say which in the rationale |

## Multi-agent cases

- One contributor per agent/runtime + model combination. If one runtime used two known models for distinct work, register two contributors. Never register the agent and its model as two contributors for the same output.
- Agents record **proposals**, never final credit. They can't approve themselves. You decide overlap: two agents reporting the same idea is one contribution.
- Preserve upstream attribution. If an agent extended another agent's idea, split the credit and record a `derived_from` relation.

## Reading the AI mix responsibly

The mix sums each AI system's share across activities. Activities where AI did a lot (often implementation or experimentation) therefore weigh more. A coding agent can top the mix while another system supplied the key ideas. The per-activity breakdown in the text and Markdown outputs shows this. Never present the largest mix share as intellectual leadership or authorship. If you want to name a lead AI contributor, set `ai_lead` explicitly, with a rationale.

## Known limitations

- Judgments are subject to retrospective bias, motivated reporting (both under- and over-reporting) and co-author disagreement. Record how you resolved disagreements in rationales or limitations.
- The 1/2/5 scale, equal activity weights and 5 pp resolution are normative choices, not validated ratios.
- How finely you split work into units changes results. Keep the granularity comparable within an activity.
- Evidence references show where records are; they don't prove what happened.
- Basis points are a storage format. A share of 2,350 bp is no more precise than your judgment, so the validator warns about such values.
