# Nystagmus Research: heartbeat and head oscillations

Research by Lisha Angral and Manan Bhateja (NSUT B.Tech project). A webcam
tracks head oscillations; a Polar H9 chest strap records every heartbeat
interval on the same clock.

| Folder | What it is |
|---|---|
| `goal1/` | Earlier initiative: snapshot HRV at detected oscillations. Its report figures and headline numbers come from **simulated** sessions (`goal1/tools/generate_simulated_sessions.py`); do not cite them as observed data. |
| `goal3_1_recording/` | Goal 3 full-session recorder and the real data: 8 sessions, 23,916 RR intervals, 92 manually verified oscillations (`goal3_1_recording/private_data/sessions/`). See `goal3_1_recording/README.md`. |
| `goal3_2_model/` | **Forecasting study** on the Goal 3 data: code, scripts, tests, report chapters, figures and study material. Start with `goal3_2_model/HANDOVER.md`. |
| `goal3_3_results/` | Model results, part 1: A0/A1, day recalibration, comparisons, final tables, run logs. |
| `goal3_4_results_a2_a5/` | Model results, part 2: A2, A3 (incl. dynamic horizon), A4, A5. |

Goal 3 is split into these four folders because GitHub's web upload accepts at
most 100 files at a time; each folder is under that limit.

**Main result (single participant, tested on unseen recording days):**
- A one-second hazard model on heart-rate level and oscillation history warned
  before 90.1% of oscillations (82 of 91) at a 90-second window.
- That is 62% fewer misses than a random alarm that is on for the same time,
  at about 10 false alarms per hour.
- Oscillations were more likely when heart rate was lower than usual for that
  day.

Quick links:
- Results: `goal3_3_results/final/VERDICT.md`
- Study and viva guide: `goal3_2_model/study/00_INDEX.md`
- Report LaTeX: `goal3_2_model/report/model_chapters.tex`
- Decision log with citations: `goal3_2_model/DECISIONS.md`

The pre-final report PDFs in this folder are the authors' working copies.
