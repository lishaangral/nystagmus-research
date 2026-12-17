# Study guide: forecasting head-oscillation onset (Goal 3 modelling)

Plain-language study material for the modelling, applications and future-work
chapters of the report, and for the viva. Read in order. Every number here
comes from files in `../../goal3_3_results/`; the file is named where it matters.

| # | File | What it covers | Report section |
|---|---|---|---|
| 1 | [01_the_story.md](01_the_story.md) | Why predict, why a forecast, use cases, turning recordings into one decision per second | Forecasting §1–3, Applications |
| 2 | [02_inputs.md](02_inputs.md) | Exactly what the model is fed: heartbeat features, the within-day z-score, event history, real example rows | §3 features |
| 3 | [03_training_and_testing.md](03_training_and_testing.md) | Nested leave-one-day-out, tuning, no rebalancing, specification of every model | §4 |
| 4 | [04_metrics.md](04_metrics.md) | Why not accuracy, ROC-AUC, confusion matrix, event-level warnings, the random alarm and its research basis, why 10 false alarms/hour | §4.3 |
| 5 | [05_models_explained.md](05_models_explained.md) | Logistic regression, elastic net, "hazard", the 1 − (1 − h)^H formula, and A0–A5 with every variant; the final model's weights and outputs | §5 |
| 6 | [06_results_and_verdict.md](06_results_and_verdict.md) | Master comparison, the final model at every horizon, what it showed, limits | §6–8 |
| 7 | [07_speaking_guide.md](07_speaking_guide.md) | What to say on each slide and which figure to show | (presentation) |
| 8 | [08_viva_questions.md](08_viva_questions.md) | Every likely question with a short answer | (viva) |
| 9 | [09_cheatsheet.md](09_cheatsheet.md) | Numbers to memorise and a glossary | — |
| 10 | [10_report_review.md](10_report_review.md) | Issues found in the pre-final report and what to check before submission | — |

**If you have 10 minutes:** read `07_speaking_guide.md` and `09_cheatsheet.md`.

**The one-sentence summary:**
> Every second, the final model looks at the heartbeats received so far and the
> timing of earlier oscillations, and estimates the chance that an oscillation
> starts within the next H seconds. At a 90-second window it warned before
> 82 of 91 oscillations (90.1%), with 62% fewer misses than a random alarm that
> is on for the same time, at about 10 false alarms per hour.

**Figures** live in `../report/figures/`. **LaTeX** for the report is
`../report/model_chapters.tex` plus `../report/bibitems.tex`.
