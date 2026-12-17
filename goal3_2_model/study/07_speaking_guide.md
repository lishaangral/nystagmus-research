# 7. Speaking guide (what to say, which figure to show)

Figures are in `../report/figures/`. Keep the slides visual, and say the words.

**Slide 1: The question.** Show `fig_application_loop.png`.
> "Chapter 7 described the heartbeat around 92 verified oscillations. Next we
> asked whether the heartbeat can warn us *before* one starts, because only a
> warning gives time to act."

*Why predict:* the camera already detects, and detecting is too late.

**Slide 2: What the model does.** Show `fig_decision_timeline.png`.
> "Every second the model gives the chance that an oscillation starts within
> the next H seconds, like a weather forecast. An alarm turns on when that
> chance is high enough."

Point at the figure:
- black line = now;
- blue bars = the past, 10 s–5 min;
- pink = the forecast window;
- green = the oscillation, which is skipped.

Facts: 16,954 decisions; all 92 oscillations kept; past data only.

**Slide 3: What it sees.** Show the short features table.
> "Two inputs. First, the average gap between heartbeats, compared with that
> day's normal. Second, the timing of earlier oscillations, because they
> cluster: 66 of 92 come within a minute of another."

**Slide 4: Fair testing.** Show `fig_validation.png`.
> "Every model was tested on a day it never saw. All tuning used the other
> seven days. We repeated this for all eight days."

Notes: split by day, not by second (no leakage); no rebalancing.

**Slide 5: Judging success.** Three short points.
> "Accuracy is misleading: always saying 'no' is 89% accurate and catches
> nothing. Our main score is the share of oscillations warned in advance,
> keeping false alarms at or below 10 per hour. We compare each model with a
> random alarm that is on for the same time, which comes from seizure-warning
> research, to show it isn't luck."

**Slide 6: Six approaches.** Show `fig_approach_ladder.png`.
> "Each approach changes one thing: A0 uses history only; A1 adds heart rate;
> A2 changes the learner to trees; A3 changes the target to the next second;
> A4 learns features from raw beats; A5 finds states without labels."

**Slide 7: Which heartbeat measure.** Show `fig_signature_check.png`.
> "The average gap between beats was the useful measure: a lower heart rate
> than usual meant higher risk. The variability signatures from Findings 2
> and 3 added nothing on new days. They likely reflect heart-rate level."

**Slide 8: Comparison.** Show `fig_model_comparison.png` (master table as
backup) and `fig_heart_rate_gain.png`.
> "Heart rate ranks risky moments better within a day, improving on 5 of 6
> days, but needs history to know how busy the day is. Trees and MiniRocket
> did worse."

**Slide 9: Final model.** Show `fig_dynamic_horizon.png`.
> "Our final model learns the risk for the next second, so one model serves
> any warning window. At 90 seconds it warned before 90% of oscillations,
> 82 of 91, with 62% fewer misses than a random alarm, at about 10 false
> alarms per hour. It works best between 45 and 90 seconds."

**Slide 10: A real day.** Show `fig_risk_timeline.png`.
> "On an unseen day, risk is low, rises with the oscillations and falls after.
> Its weakness: the first oscillation of a day is hard to warn."

**Slide 11: Verdict.**
- Heart rate carries information; lower than usual means higher risk.
- It's a slow level, not variability.
- Clustering is the strongest predictor, and heart rate adds on top.
- Simple models won.
- 90% warned, 62% fewer misses than chance.

Limits: one person; the alarm is on about 1/3 of the time; the first
oscillation is hard; not tested live.

**Slide 12: Applications and future work.** Show `fig_application_loop.png`.
> "A forecast could trigger a calming cue before an oscillation, as wearables
> already do for freezing of gait in Parkinson's. Next: more participants,
> live testing, and a trial of whether the cue helps."

**Backup slides:** model specification table (03); master table (06); budget
sweep table (04); confusion-matrix figure with per-second scores.

**60-second opening:**
> "In Chapter 7 we described how the heartbeat behaves around 92 verified head
> oscillations. We then asked whether it can warn us before an oscillation
> begins, because only a warning leaves time to act. We framed it as a
> forecast: every second the model estimates the chance an oscillation starts
> within the next H seconds, and an alarm turns on when that chance is high.
> We tested six approaches, each changing one thing, on days the model had
> never seen. The final model warned before 90% of oscillations at a
> 90-second window, with 62% fewer misses than a random alarm."
