# Goal 3: Full-Session Video and RR Recorder

Goal 3 records Manan's complete webcam session together with every heartbeat
interval received from the Polar H9. The program marks moments where a head
oscillation may have occurred, after which Manan reviews the full video and
records the real start and end times in `actual oscillations.csv`. Those
verified times are then matched with the RR intervals from the same session to
investigate whether a repeatable heart-rate pattern appears before a head
oscillation.

## Purpose

Goal 3 records the complete experiment so that Manan can manually review the
full video and decide exactly when real head oscillations occurred.

The research objective is to discover whether any repeatable RR-interval or HRV
signature occurs before manually confirmed oscillations. Goal 3 is not intended
to produce an early-warning or oscillation-onset prediction model.

The program provides candidate timestamps to make navigation easier, but it
does not automatically decide the final onset or end of an oscillation.

**IMPORTANT: For every RR-interval or HRV analysis, follow the start and end
times in `actual oscillations.csv`. It is the authoritative ground-truth file.
Never use `probable oscillations.csv` as the final oscillation-time source; its
timestamps are only hints for navigating the video.**

Goal 3 combines:

- Goal 1's original nose tracker and oscillation trigger;
- one continuous full-session video;
- every RR interval received from the Polar H9; and
- a CSV containing every suspected-oscillation timestamp.

There is no baseline calibration and no cooldown.

## What happens when it runs

```text
Full video recording starts immediately
                +
Polar H9 connection runs in the background
                +
Goal 1 nose tracking starts immediately
                |
                v
Every RR interval is stored when received
                |
                v
Every four-reversal Goal 1 trigger writes a video timestamp
                |
                v
Press Esc to finish and safely close all files
```

If the Polar is still connecting, video and nose detection continue. Wait for
the green heart-rate display before beginning the activity if complete RR
coverage is required.

## Oscillation-candidate detection

The detector reproduces Goal 1's original logic:

- MediaPipe nose landmark;
- EMA filtering with alpha `0.4`;
- horizontal velocity threshold of one pixel;
- direction change when current and previous velocities have opposite signs;
- trigger after four direction changes; and
- reset a partial count after two seconds without another reversal.

Goal 1's actual two-second rule is an inactivity timeout. It does not require
all four reversals to fit inside one strict two-second window.

After a trigger, the direction-change count resets to zero and detection
continues immediately. There is no cooldown, so one long oscillation may create
multiple nearby candidate timestamps. This is intentional because the full
video will be reviewed manually.

## Session files

Every run creates:

```text
goal3_1_recording/private_data/sessions/SESS_.../
|-- full_session.mp4
|-- rr_intervals.csv
|-- probable oscillations.csv
|-- actual oscillations.csv
|-- video_link.txt
`-- session_metadata.json
```

### `full_session.mp4`

One clean 640 x 360 video from the first captured frame until `Esc` is pressed.
Live HUD text is not burned into the saved video.

The webcam and MediaPipe nose tracker continue operating on the original
1280 x 720 frame. A separate clean copy is downscaled with area interpolation
immediately before it is written to the MP4. Reducing the saved resolution does
not change nose tracking, EMA filtering, oscillation detection, RR recording or
candidate timestamps.

The writer uses the monotonic session clock to maintain a constant 30-FPS
timeline. When processing is slower than 30 FPS, frames are duplicated rather
than allowing video playback time to drift away from session time.

### `rr_intervals.csv`

One row is stored for every RR interval:

```text
RR_Index
RR_Time_s
RR_Timestamp_UTC
RR_Interval_ms
Heart_Rate
Packet_Received_s
Valid
Timing_Reset
```

The Bluetooth Heart Rate Service supplies RR durations rather than an
individual sensor-clock timestamp for every beat. Beat times are reconstructed
from the ordered RR sequence and anchored to local packet-reception time.

The columns mean:

- `RR_Index`: sequential RR-row number within the session.
- `RR_Time_s`: reconstructed session-clock time at which the RR interval ends.
- `RR_Timestamp_UTC`: the same reconstructed interval-end time expressed in
  UTC.
- `RR_Interval_ms`: duration between the two heartbeats, in milliseconds.
- `Heart_Rate`: heart-rate value reported in the Bluetooth packet. The same
  value may be repeated when one packet contains multiple RR intervals.
- `Packet_Received_s`: session-clock time when the laptop received the
  Bluetooth packet. This is not the individual heartbeat time.
- `Valid`: `1` when the RR interval is between 300 and 2000 milliseconds;
  otherwise `0`.
- `Timing_Reset`: `1` when RR timing was initialized or re-anchored after a
  timing discontinuity.

`RR_Time_s` represents the end of an interval. Its approximate start is:

```text
RR_Interval_Start_s = RR_Time_s - (RR_Interval_ms / 1000)
RR_Interval_End_s   = RR_Time_s
```

For analysis, normally use rows with `Valid = 1`. Do not calculate a
successive RR difference or RMSSD across a `Timing_Reset` boundary, because the
reconstructed time sequence was re-anchored there. The RR duration itself may
still be usable when `Valid = 1`; the reset mainly warns about timeline
continuity.

### `probable oscillations.csv`

One row is written for every Goal 1-style trigger:

```text
Candidate_ID
Session_Time_s
Video_Time_s
Readable_Video_Time
Video_Frame
Timestamp_UTC
```

`Readable_Video_Time` looks like `00:08:32.430`. Open the full video and seek to
approximately that time to inspect the suspected oscillation.

These rows are navigation hints, not final research labels.

**Do not use this file to decide when a real oscillation started or ended. Use
`actual oscillations.csv` for that purpose.**

### `actual oscillations.csv`

This is the human-reviewed ground-truth file. A blank template is created for
every new session. After watching the full video, add one row for every real
oscillation with both its manually verified start time and end time. The
synchronized session and UTC times are derived from `video_start_s` in the
metadata.

**This is the file that must be followed for all verified oscillation start
times and end times. All RR and HRV analysis must use this file, not
`probable oscillations.csv`.**

Its columns are:

```text
Oscillation_ID
Start_Video_Time_s
Start_Readable_Video_Time
End_Video_Time_s
End_Readable_Video_Time
Start_Session_Time_s
End_Session_Time_s
Duration_s
Start_Timestamp_UTC
End_Timestamp_UTC
Source
Notes
```

Each row represents one complete verified oscillation event. `Duration_s` is
calculated as:

```text
Duration_s = End_Video_Time_s - Start_Video_Time_s
```

Do not estimate an end time when it cannot be seen clearly. Record that event
for later review instead of inventing a value.

The manually reviewed times are currently noted from the Windows video player
at whole-second resolution. A value such as `00:13:11.000` does not mean that
onset was measured with millisecond precision; it means onset was observed in
the second displayed as `13:11`. Treat these annotations as having
approximately one-second resolution.

If the observed start and end have the same displayed second, `Duration_s` is
stored as `0.000000` and the `Notes` column explains that the true sub-second
duration is unresolved. It does not mean that no oscillation occurred.

### Understanding the time columns

The start columns describe the verified onset in different time systems. The
corresponding end columns describe the verified end in those same time systems.

#### `Start_Video_Time_s` and `End_Video_Time_s`

These are the start and end positions measured in seconds from the beginning of
`full_session.mp4`.

For example:

```text
Start_Video_Time_s = 683.000000
```

means that the verified oscillation begins 683 seconds after the video begins.

#### `Start_Readable_Video_Time` and `End_Readable_Video_Time`

These are the numeric video times written in a format that is easier for a
person to use in a video player:

```text
683 seconds = 00:11:23.000
```

The numeric and readable start columns therefore contain the same information:

```text
Start_Video_Time_s:         683.000000
Start_Readable_Video_Time:  00:11:23.000
```

Use the readable video times when opening the video and marking an event. Use
the numeric video times when performing calculations in code.

#### `Start_Session_Time_s` and `End_Session_Time_s`

The session clock begins when the program starts. The first video frame is
usually recorded a few seconds later because the program must initialize the
camera, video writer and other session files.

The session metadata stores this delay as `video_start_s`:

```text
Start_Session_Time_s = Start_Video_Time_s + video_start_s
End_Session_Time_s   = End_Video_Time_s + video_start_s
```

For session `SESS_20261122_202328`:

```text
Start_Video_Time_s:    683.000000
video_start_s:           3.972811
Start_Session_Time_s:  686.972811
```

Use the start and end session times to match an oscillation with `RR_Time_s` in
`rr_intervals.csv`, because all three values use the same session clock.

For example, the 30 seconds of RR data immediately before that oscillation are:

```text
656.972811 <= RR_Time_s < 686.972811
```

In summary:

```text
Start/End_Readable_Video_Time  -> manually marked positions in the video
Start/End_Video_Time_s         -> numeric video positions for calculations
Start/End_Session_Time_s       -> event boundaries aligned with RR intervals
Start/End_Timestamp_UTC        -> event boundaries as absolute date and time
```

## Pairing verified oscillations with RR intervals

Always pair files from the same `SESS_...` directory. Never combine an event
from one session with RR rows from another session.

For an event in `actual oscillations.csv`, define:

```text
T_start = Start_Session_Time_s
T_end   = End_Session_Time_s
```

Then select RR rows from that session's `rr_intervals.csv` using `RR_Time_s`:

```text
Pre-oscillation window:
T_start - 60 <= RR_Time_s < T_start

During-oscillation window:
T_start <= RR_Time_s <= T_end

Post-oscillation window:
T_end < RR_Time_s <= T_end + 30
```

To place every RR interval on an onset-centered timeline, calculate:

```text
Relative_Time_From_Onset_s = RR_Time_s - T_start
```

Interpret it as follows:

- a negative value occurred before verified onset;
- zero represents verified onset;
- a value from zero through `Duration_s` occurred during the annotated event;
  and
- a value greater than `Duration_s` occurred after the event.

For a strictly pre-onset analysis, include only RR intervals whose
`RR_Time_s < T_start`. An interval whose end time falls after onset may have
started before onset, so boundary-crossing intervals should be flagged or
handled consistently.

Use these timestamps for these purposes:

```text
Start/End_Readable_Video_Time  -> manually navigate and review the video
Start/End_Video_Time_s         -> numeric positions inside the video
Start/End_Session_Time_s       -> pair verified events with RR_Time_s
Start/End_Timestamp_UTC        -> audit the same moments across external data
RR_Time_s                      -> pair each RR interval with the verified event
Packet_Received_s              -> Bluetooth delivery diagnostics only
```

Do not match RR intervals using readable video time or `Packet_Received_s`.
The correct within-session comparison is always between
`Start/End_Session_Time_s` and `RR_Time_s`.

### Worked pairing example

For `ACT_0001` in session `SESS_20261122_202328`:

```text
Start_Session_Time_s = 686.972811
End_Session_Time_s   = 689.972811
Duration_s           = 3.000000
```

The corresponding RR windows are:

```text
Pre:     626.972811 <= RR_Time_s < 686.972811
During:  686.972811 <= RR_Time_s <= 689.972811
Post:    689.972811 <  RR_Time_s <= 719.972811
```

For an RR row with `RR_Time_s = 681.500000`:

```text
Relative_Time_From_Onset_s
= 681.500000 - 686.972811
= -5.472811 seconds
```

That RR interval ended approximately 5.47 seconds before verified onset.

### `session_metadata.json`

Records session timing, camera/video settings, detector parameters, final RR
and candidate counts, the RR timestamping method, and manual-review status.

A reviewed session with no confirmed oscillations has a header-only
`actual oscillations.csv` and the following metadata:

```text
manual_review_status: completed
manual_review_result: no_verified_oscillations
verified_oscillation_count: 0
```

This distinguishes a true zero-oscillation session from a session whose video
has not been reviewed yet. New recordings begin with
`manual_review_status: not_reviewed`.

While only part of a video has been reviewed, the status is `in_progress` and
`verified_oscillation_count` records how many confirmed events have been added
so far. Change the status to `completed` only after the full video review is
finished.

A completed review containing verified oscillations uses:

```text
manual_review_status: completed
manual_review_result: verified_oscillations_present
verified_oscillation_count: N
```

### `video_link.txt`

Stores the Google Drive URL for the session's uploaded `full_session.mp4`.
Paste the link after `Google Drive video URL:`. This keeps the recording
discoverable if the large local MP4 is later removed to save disk space.

```text
Session ID: SESS_YYYYMMDD_HHMMSS
Google Drive video URL: https://drive.google.com/...
```

## Installation

Run from the repository root. Python 3.11 is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r goal3_1_recording/requirements.txt
```

## Recording a session

1. Moisten and wear the Polar H9 strap.
2. Disconnect it from any phone application.
3. Face the webcam with your complete head visible.
4. Run:

```powershell
python goal3_1_recording/OscillationTracker.py
```

5. Confirm that the heart-rate display turns green.
6. Perform the recording activity.
7. Press `Esc` once to stop safely.
8. Wait for the terminal to print the saved session path.

Do not close the terminal abruptly because the MP4 and CSV files need to be
finalized.

## Reviewing the session

Open `probable oscillations.csv`. For each row:

1. Read `Readable_Video_Time`.
2. Seek to that point in `full_session.mp4`.
3. Review several seconds before and after it. The automatic time is the point
   at which the detector reached its trigger; it is not guaranteed to be the
   exact oscillation onset.
4. Manually identify the true start and end of every confirmed oscillation.
5. Send the session ID and the verified start/end video-time pairs in this
   form:

```text
Session: SESS_YYYYMMDD_HHMMSS
00:11:23 - 00:11:27
00:11:40 - 00:11:44
```

6. Enter one event per row in `actual oscillations.csv`. The numeric video
   times, session times, UTC timestamps and duration are calculated from the
   verified start/end pair; they are not guessed from the automatic trigger.

A dedicated full-video annotation tool can be added later. Goal 3 currently
preserves the complete raw session and supplies candidate locations.

## How reviewed events will be analyzed

For every event in `actual oscillations.csv`, the analysis will align the RR
sequence around the reviewed event time:

```text
-60 seconds                              Event                         +30 seconds
|------------------------------------------|--------------------------------|
                                    t = 0 seconds
```

The initial analysis will examine:

- the raw RR trajectory;
- successive RR differences;
- rolling 30-second RMSSD;
- mean RR and mean heart rate;
- RR/heart-rate slopes; and
- changes relative to matched non-oscillation periods from the same session.

The objective is to report whether a pattern repeats across independent events
and sessions. It is equally valid to find that no consistent pattern exists.

Events with another oscillation inside their pre-event window will be marked as
clustered and analyzed separately. They should not automatically be treated as
independent clean events.

Thirty-second RMSSD will be the primary short-window HRV summary. Shorter
changes may be explored alongside the raw RR intervals, but should be
interpreted cautiously during active or cognitively demanding conditions.

## Automated verification

```powershell
python -m unittest discover -s goal3_1_recording/tests -v
python -m py_compile goal3_1_recording/core.py goal3_1_recording/OscillationTracker.py
```

The tests verify Goal 1 trigger behavior, immediate repeated triggers without a
cooldown, inactivity reset, zero-velocity behavior, RR reconstruction and
constant-rate video-time mapping.

## Privacy and research limitations

This repository versions the Goal 3 RR logs, manually verified
`actual oscillations.csv` labels, session metadata and `video_link.txt` files.
The automated `probable oscillations.csv` files and raw `full_session.mp4`
recordings are excluded from Git. Raw videos must be backed up separately and
referenced through `video_link.txt`.

RR logs and verified event labels are physiological research data. If the Git
repository is public, these versioned files are also public and remain in Git
history even if they are deleted in a later commit. Do not add participant
names, contact details, private sharing credentials or raw identifiable video.

Candidate timestamps are produced by computer vision and may contain false
positives or multiple timestamps for one event. Manual review supplies the
final labels. This remains participant-specific research, not a diagnostic or
medical system. Any repeated signature would show temporal association, not
prove that stress or autonomic change causes an oscillation.
