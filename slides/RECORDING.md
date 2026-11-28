# How we record the final video

Limit 5:00. Planned 4:38 at 150 words a minute, 4:54 if read at 140. Lines and times are in [SCRIPT.md](SCRIPT.md) (also each slide's speaker notes); the app clicks are in [DEMO.md](DEMO.md).

| Member | Slides | Time | Builds (`[click]`) |
|---|---|---|---|
| Lohith P | 1-7 (demo on 7) | 0:00-1:44 | slide 2: 3 clicks; 4: 2; 5: 2 |
| Sri Charan | 8-12 (demo on 12) | 1:44-2:58 | 10: 2; 11: 2 |
| R Anish Reddy | 13-19 (demo on 17) | 2:58-4:35 | 15: 2; 16: 1 |

## Setup (all three)

- Windows laptop with desktop PowerPoint. The deck uses Segoe UI (on every Windows laptop); PowerPoint would not embed fonts on the build machine, so record on Windows.
- External or headset mic, quiet room, the same mic for slides and demo. One take per member; you may restart any single slide.
- Lohith keeps the master `LatentX_A3_video_final.pptx`; each member works on a copy and records only their slides.

## Step 1: your demo clip (before the slides)

1. Prepare the app as in DEMO.md (80% zoom, F11, every page warmed once, your heading at the top).
2. Clipchamp (comes with Windows) > Record > **Screen and camera**. Put the camera **bottom right, about 360x270 px** (the corner right of x 1440 and below y 760 on a 1920x1080 frame, kept empty in the app layout and on every slide).
3. Say the DEMO.md lines while clicking. Trim to the slot: 19 s (W1), 19 s (W2), 18 s (W3); up to 2 s over is fine. Export **1080p** as `demo_w1.mp4`, `demo_w2.mp4`, `demo_w3.mp4`.

## Step 2: record your slides

1. Select your first slide. Slide Show > **Record** > From Current Slide.
2. Camera on, **bottom right, about 360x270 px**; same size and place for all three. Mic on. The notes pane shows your lines, with the stressed word in `**bold**` and ` / ` for pauses.
3. Speak at the script pace; press the right arrow at each `[click]`.
4. On your demo slide (a full-screen cue card) say the demo lines too: if the clip later fails, the card is the fallback.
5. Stop after your last slide; play back; re-record any slide that ran long (Record > Clear > Clear Recording on Current Slide).
6. File > Export > Create a Video > **Full HD (1080p)**, Use Recorded Timings and Narrations. Save as `part_w1.mp4`, `part_w2.mp4`, `part_w3.mp4`.

## Step 3: join in Clipchamp

1. New video, 16:9. Drag in `part_w1`, `part_w2`, `part_w3` in order.
2. At each demo slide, place your demo clip on the track above the card, starting where you begin the demo lines; mute the slide audio under it if both have voice.
3. Export **1080p MP4** as `LatentX_DAS732_A3_video.mp4`.

## Step 4: check before submitting

1. Length under 5:00 (aim 4:35-4:45). If long, re-record only the slide that ran over.
2. Play it at about 640x360: every number spoken must be readable on screen, and the camera never covers a label (`rendered/webcam_check/`).
3. One sound level; no gap over 2 s between parts.
4. Watch it end to end together: every slide readable at a small size, the camera never covers a number, and each of you can explain every number you said.

## If your part runs long

Time your own slides once before recording (phone stopwatch, read from the notes). Your share of the 5:00: Lohith at most 1:55, Sri Charan at most 1:20, Anish at most 1:40 (that already counts the demo). If you are over, drop these lines, in this order; each is safe to drop because the slide still shows it:

| Member | Drop | Saves |
|---|---|---|
| Lohith | slide 6: "with almost no assault or burglary from June" (the K2 line on the slide says it) | 3 s |
| Lohith | slide 1: "What did it learn?" (go straight to "How the form was filled in") | 1 s |
| Sri Charan | slide 11: "So, kinds of places?" | 2 s |
| Sri Charan | slide 9: "mostly tiny" | 1 s |
| Anish | slide 15: "two generic ones and vehicle theft" (the diagram says it) | 2 s |
| Anish | slide 14: "Suspiciously high." | 1 s |

Do not drop a slide: each member's five slides are the five steps of their workflow, which is what the video is graded on. Do not speed up the numbers; slow, clear numbers matter more than the last few seconds.
