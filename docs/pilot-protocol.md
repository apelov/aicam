# Pilot protocol (draft)

AICAM is an **unvalidated measurement proposal**. This pilot is meant to find out where it fails, not to show that it works.

## Participants

- Start with 5–10 volunteer researchers. This is a starting target, not a statistically powered sample.
- If feasible, include several domains (computational and experimental, including non-CS fields) and a range of AI use (chat assistants only, coding agents, autonomous experimental agents).
- Obtain informed consent. Agree in writing how interaction logs and unpublished results are accessed, stored, redacted and deleted. Prefer redacted or summarized workflows.

## Procedure

1. **Baseline:** each participant completes the manual matrix for a recent paper retrospectively and records the time taken.
2. **Prospective arm:** for a new project, agents record proposals as the work proceeds (`templates/AGENTS.md`). The researchers review them and produce an AICAM-2 record.
3. **Independent attribution:** where consent allows, two reviewers independently attribute the same redacted workflow.
4. **Debrief:** a short interview on comprehension, burden and disagreements.

## Measures

- **Agreement:** per-activity shares and AI-mix rankings between the two reviewers, and between retrospective and prospective records. Investigate disagreements qualitatively. Don't assume the prospective record is ground truth.
- **Sensitivity:** equal vs. alternative activity weights; importance vs. equal unit weighting; splitting one unit into two (granularity).
- **Taxonomy:** whether separate `literature_review` and `data_curation` activities are needed (especially outside CS), and which activities overlap in practice (e.g. criticism and analysis).
- **Unknown handling:** how often unknown is used, and whether reviewers apply it consistently.
- **Comprehension:** whether readers can tell an activity's AI share from an agent's share of AI credit, and whether readers misread the AI mix as intellectual leadership.
- **Burden:** time to complete the matrix and review proposals.
- **Reproducibility:** whether a third person recomputes the reported numbers from the approved record.

## Analysis and reporting

Report descriptive results and qualitative findings. State the limitations: a small convenience sample, self-selection, and the researchers' interest in the method. Don't claim general validity. Revise the specification based on the evidence, bump `spec_version`, and document compatibility and migration.
