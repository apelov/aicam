# AICAM v0.1.0 contribution matrix (manual, no software needed)

**Project:** ____________________ **Scope:** contributions retained in ____________________  
**Rounding resolution:** 5 pp (default) **Date:** __________ **Reviewed by all co-authors:** ☐

## 1. Register AI systems

List each AI system as it was actually used. Write "unknown" for anything you do not know. Never guess a model version.

| Short name | Agent / interface (runtime) | Provider | Exact model | Notes |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |

Use **Unspecified AI** for work you know was AI-generated but cannot trace to a specific system.

## 2. Fill one row per activity

Shares are percentages **of that activity only**. Every applicable row must add up to 100. Put credit you cannot attribute in **Unknown**; don't force it into Human or AI. For an activity that wasn't part of the research, write **N/A** and give a reason. For one you didn't assess, write **Not assessed** and disclose it.

| Activity | Status (applicable / N/A / not assessed) | Human % | AI system 1 % | AI system 2 % | AI system 3 % | Unknown % | Row total | What were these shares of? (denominator) | Reason / evidence |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| Conceptualization | | | | | | | 100 | | |
| Methodology | | | | | | | 100 | | |
| Implementation | | | | | | | 100 | | |
| Experimentation | | | | | | | 100 | | |
| Analysis & interpretation | | | | | | | 100 | | |
| Scientific criticism | | | | | | | 100 | | |
| Manuscript writing | | | | | | | 100 | | |
| Visualization | | | | | | | 100 | | |

**Do not count** spelling, grammar-only edits, formatting, reference formatting, routine translation or LaTeX fixes. **Do count** retained ideas, methods, code, experiment execution, analysis, substantive criticism and substantive writing, even if the wording didn't survive verbatim.

## 3. Compute the two results

**AI share per activity** = sum of the AI columns in that row.

**AI mix** (only over applicable, assessed rows):

1. For each AI system, add its percentages over all applicable rows → *system total*.
2. Add all the system totals → *AI total*.
3. Each system's mix share = system total ÷ AI total × 100.

The mix is a share of the **AI credit only**. It is not a share of the paper, and it never includes Unknown.

**Rounding to 5 pp (largest remainder):** divide each exact share by 5 and keep the whole parts. Then add 1 to the parts with the largest fractional remainders until the parts sum to 20 (that is, 100 %). If remainders tie, round in this order: AI, Human, Unknown for activity rows; alphabetical by system name for the mix. Show a positive share that rounds to 0 as `0%*`.

*Worked example (Appendix A of the brief):* the system totals are Codex 180, Claude 135, Mistral 75 and DeepSeek 65, so the AI total is 455. Exact shares are 39.6 %, 29.7 %, 16.5 % and 14.3 %. Divided by 5: 7.91, 5.93, 3.30 and 2.86. Floors are 7, 5, 3 and 2, which sum to 17, so 3 increments remain. They go to the largest remainders: Claude (.93), Codex (.91) and DeepSeek (.86). Result: **Codex 40 %, Claude 30 %, Mistral 15 %, DeepSeek 15 %**.

## 4. Write the statement

Copy `manual-statement.tex` (LaTeX with `aicam.sty`), or paste this plain-text form:

```text
AI CONTRIBUTION STATEMENT (AICAM v0.1.0) — AICAM-1 (estimated)
Activity                    AI   Human  Unknown
Conceptualization          __%    __%     __%
...
AI mix (share of attributed AI credit only, not of the paper): ____.
AI systems (contribution credit, not authorship): ____.
Author estimates; equal activity weights; 5 pp resolution. Routine proofreading,
formatting and other mechanical assistance excluded.
Limitation: ____. Human authors retain scientific responsibility for this work.
```
