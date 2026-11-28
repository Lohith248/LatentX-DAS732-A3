# How to record your part

The whole video must be **under 5 minutes**. Each of us records our own slides and a 20-second app demo; Lohith joins the three parts. Each person opens with their name ("Hi, I'm ...") on their first slide, which shows their name at the top left.

| Who | Slides | Demo on | Time | Your limit |
|---|---|---|---|---|
| Lohith | 1-6 | slide 6 | 0:00-1:52 | 2:00 |
| Sri Charan | 7-10 | slide 10 | 1:52-3:05 | 1:18 |
| Anish | 11-16 | slide 14 | 3:05-4:40 | 1:40 |

You need: a Windows laptop with PowerPoint, a headset or earphone mic, a quiet room, and Chrome.

## 1. Practise once (5 minutes)

Read your lines from `SCRIPT.md` aloud with a phone stopwatch. They are the same as the speaker notes in the deck. Say them like you are explaining to a friend, not reading: look at the camera, not the notes, for the number you are stressing. **Bold** is the word to stress, `/` is a short pause, and `[click]` means press the right arrow.

If you are over your limit, skip these lines (the slide already shows them):

- Lohith: "and from June simple assault almost vanishes" (slide 5); "Prompt identity theft on days one to three is real, so we keep it" (slide 4)
- Sri Charan: "so reports stack on single points" (slide 7); "even though no model knew where a district is" (slide 9)
- Anish: "Too good." (slide 11); "the naming codes were doing that work" (slide 13)

Never rush the numbers. Say every number exactly as written.

## 2. Record your app demo (20 seconds)

1. Start the app (see "Run the app" below). Open it in Chrome at `http://localhost:8501`.
2. Zoom to **80%** (Ctrl and minus, twice) and press **F11** for full screen.
3. Open your page once so it loads, press **F5**, then scroll until your heading is at the top:
   - Lohith, When page: **Feedback loop: de-heap the recalled dates**
   - Sri Charan, Where page: **Feedback loop: change the unit, compare mix instead of volume**
   - Anish, What page: **Feedback loop: remove the paperwork signal**
4. Open **Clipchamp** (built into Windows) > Record > **Screen and camera**. Put your camera **small, in the bottom-right corner**.
5. Do the clicks and say the lines from `DEMO.md`. Check that the numbers on screen match the table there.
6. Trim to about 20 seconds and export at **1080p**.

## 3. Record your slides

1. Open `LatentX_A3_video_final.pptx` and click on your first slide.
2. **Slide Show > Record > From Current Slide.**
3. Turn the **camera on** and keep it in the **bottom-right corner**. That corner of every slide is left empty for it. Mic on.
4. Your lines are in the notes at the bottom of the recording window. Press the **right arrow** at every `[click]`.
5. On your demo slide, say the demo lines too (in case the clip fails).
6. Stop after your last slide. Play it back. To redo one slide: Record > Clear > Clear Recording on Current Slide.
7. **Put your clip on your demo slide:** Insert > Video > This Device, stretch it over the whole slide, set Playback > Start to **Automatically**.
8. Save and send the `.pptx` to Lohith.

## 4. Lohith: join and check

1. Copy each person's recorded slides into one deck, or export each part with File > Export > Create a Video > **Full HD (1080p)** > Use Recorded Timings and Narrations, and join the three in Clipchamp.
2. Export the final video as **1080p MP4**.
3. Check that it runs **under 5:00**, the sound level stays the same throughout, the camera never covers a number, and there are no long silent gaps.

## Run the app

Once per laptop, in the project folder (Python 3.12 and `uv` installed):

```
uv venv .venv
uv pip sync requirements.lock --python .venv/Scripts/python.exe
.venv/Scripts/streamlit.exe run app/Home.py
```

Wait for "You can now view your Streamlit app". If you can't set it up, record your demo on Lohith's laptop.

## Rules

- Counts are **reports, not crime**. Never call a place dangerous.
- Never name a street, building or address.
- Same mic and quiet room for everything.
- Before the viva, read `VIVA.md` and your own workflow README. You must be able to explain every number you say.
