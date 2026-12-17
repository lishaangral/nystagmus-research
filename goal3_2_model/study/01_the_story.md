# 1. The story: why predict, and how the problem is set up

## What we built, in one sentence

> **Every second, the model looks at the heartbeats recorded so far and
> estimates the chance that a head oscillation will start within the next H
> seconds.**

Every later topic is a detail of this sentence:
- **"every second"**: the decision grid;
- **"heartbeats recorded so far"**: the features, using only the past;
- **"the chance"**: a forecast, not a yes/no;
- **"within the next H seconds"**: the horizon.

## Background

- **The condition.** In infantile nystagmus the eyes oscillate involuntarily.
  In 30–50% of patients the head oscillates too. Whether the head movement
  compensates for the eyes is debated: Gresty 1982 said yes, Thomas 2015 said no.
- **The data.** We recorded Manan's heartbeat with a Polar H9 chest strap and
  his head with a webcam, on the same clock, over 8 sessions.
- **The labels.** After manual review of the full videos, there were 92
  verified oscillations.
- **Chapter 7** *described* the heartbeat around them.
- **This chapter asks the forward-looking question:** can the heartbeat warn us
  *before* an oscillation starts?

## Why prediction, and not something else

| Option | Why not, or why |
|---|---|
| Detection (spot it while it happens) | The camera already does this. Heartbeats can't detect onset (Chapter 7, Step 1: about 50%, chance). And it's too late to help. |
| Description (what the heart does around it) | That's Chapter 7. It informs, but can't act. |
| **Prediction** | The only option that leaves time to act before the oscillation. |

## Why a forecast (a probability) rather than an alarm (yes/no)

**Analogy:** a weather forecast says "70% chance of rain this afternoon". It
can't say "rain at 3:14 pm", but it is still useful. Our model says, for
example, "40% chance an oscillation starts in the next 60 s". An alarm turns on
when that number crosses a set line.

There are two reasons for this choice.
1. **Our data showed slow risk, not a sudden trigger.** There was no sharp
   heartbeat change in the seconds before onset (`exploration/03`). Instead,
   oscillations were more likely during minutes when heart rate was lower than
   usual for that day.
2. **Epilepsy research made the same move** from exact-time prediction to risk
   forecasting (Kuhlmann 2018; Stirling 2021).

## Use cases

| Use case | One line | Evidence |
|---|---|---|
| **Just-in-time cue** (main) | When risk rises, prompt slow breathing or a posture change before the oscillation | JITAI framework (Nahum-Shani 2018); breathing biofeedback changes autonomic state (Lehrer 2014); freezing of gait in Parkinson's was predicted from wearable ECG/skin conductance, 71.3% of 184 episodes, about 4.2 s ahead (Mazilu 2015) |
| **Social / work** | A discreet warning before a presentation or interview | "Standing out" is a major burden in nystagmus (McLean 2012); nystagmus is linked to lower social function (Pilling 2005) |
| **Possible future medical need** (*hypothetical*) | If head oscillation later triggered pain or headache, forecast and treat early | Head tremor goes with more neck pain in cervical dystonia, 92.3% vs 77.8% (Pal 2000); headache attacks are forecast within individuals (Houle 2017; Stubberud 2023) |
| **Research tool** | Switch on costly recording (eye tracking, high-speed video) only at high risk | About 5 h of video were reviewed by hand to find 92 events |

**Always call the medical scenario hypothetical.** We have no evidence it
occurs in nystagmus.

**Figure: `fig_application_loop.png`.** Chest strap → risk model (updated every
second) → alarm rule (threshold set for ≤ 10 false alarms per hour) → cue →
person. The green arrow back to the start is the feedback loop: the person's
response changes their heart rate, which feeds the next forecast.

## Turning recordings into a prediction problem

### The raw material
- **RR interval:** the time between two heartbeats, in ms. Heart rate =
  60,000 ÷ RR. **A longer RR means a lower heart rate.**
- **The corpus:** 8 recordings, 291.5 min, 23,916 RR intervals, 92 onsets.
  6 recordings had oscillations and 2 had none.

### Cleaning (all looking backwards only, so it could run live)
1. **Range:** 300–2000 ms kept; 12 intervals removed.
2. **Artefact:** remove a beat more than 20% from the median of the previous
   11 beats (Peltola 2012). 299 removed (1.25%), consistent with the Polar
   strap's 99.6% beat quality (Gilgen-Ammann 2019).
3. **Timing resets:** never compare beats across a clock re-anchor.

**Pitfall we hit and fixed.** The first version of the artefact filter
excluded rejected beats from its own reference median. After a genuine
heart-rate change, it then kept rejecting every beat: 685 beats removed, in
runs of up to 160. Including rejected beats in the reference fixed it.

### One decision every second
At each second t the question is: will an oscillation **start** in the next H
seconds? That gives **16,954 decision seconds**.

Share of positive seconds by horizon:

| Horizon | Positive seconds |
|---|---|
| 10 s | 4.9% |
| 30 s | 11.1% |
| 60 s | 16.8% |
| 120 s | 24.2% |

Why this fixes the old attempt (report §7.3.4):
- The old attempt used 18 oscillations and 18 quiet periods, only 36
  examples, so its 66.7% has an uncertainty of about ±15 percentage points.
- One decision per second uses all the data, the way a live device would.

### Figure: `fig_decision_timeline.png`
- **Black line:** "now" (decision second t).
- **Blue bars to the left:** heartbeat history used, six windows from 10 to
  300 s.
- **Pink box:** the forecast horizon H. If an onset lands in it, this second is
  positive.
- **Green tick:** the onset.
- **Green block:** the oscillation itself. These seconds are not decision
  points.

### Four rules that keep it honest
1. **Seconds during an oscillation are skipped, but no oscillation is
   removed.** A new one can't start during one. 66 of 92 onsets follow another
   within 60 s, so clustering is part of the behaviour; the old attempt wrongly
   removed overlapping ones. This is the recurrent-event "at-risk set"
   (Andersen & Gill 1982; Kelly & Lim 2000).
2. **Only the past is used.** A beat counts only once the laptop had
   *received* it (Bluetooth can deliver a beat about 1 s late). Oscillations
   count only once they've started. Unit tests check this.
3. **30-second warm-up.** RMSSD needs about 30 s to agree with longer
   recordings (Munoz 2015). One onset fell before 30 s, so **91 of 92 are
   scorable**.
4. **Unknown endings aren't counted as "no"** (right-censoring). In the last
   H s of a recording we can't know if an onset would have followed.

### Why one second, and why H isn't fixed
- **One second:** the labels have whole-second resolution.
- **Horizons:** the old attempt used 1, 2 or 5 s, which is the size of the
  label error. We test 5–180 s. The final model gives any horizon from one fit.
