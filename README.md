# kinetic-multicam

Turn **one static talking-head take** into a video where the camera flies and the
world changes style — without the person, their clothing, their voice or their
lip sync changing at all.

You film once, phone on a table, camera never moves. This works out where you
breathed, puts the camera cuts on those breaths, and writes the whole
video-to-video prompt for you.

<img width="640" alt="one take in, camera moves out" src="docs/before-after.jpg">

## Why cut on breaths

Cut in the middle of a sentence and the viewer feels the edit — the picture
changed while the thought was still going. Cut where the speaker had already
paused and the identical edit disappears into the rhythm.

Finding those pauses to a hundredth of a second is not something anyone should
be doing by hand in a timeline.

## Install

Requires `ffmpeg` and `ffprobe`. Nothing else — no model to download, no API
key, no GPU.

```bash
git clone https://github.com/LL-Station/kinetic-multicam.git
cd kinetic-multicam
python3 scripts/analyze.py your-video.mp4
```

To use it as an [Agent Skill](https://code.claude.com/docs/en/skills) so you can
just say *"run kinetic multicam on my-video.mp4"*:

```bash
git clone https://github.com/LL-Station/kinetic-multicam.git \
  ~/.claude/skills/kinetic-multicam
```

Agent Skills follow an open standard, so the same folder also works in other
agents that read `~/.agents/skills/`.

## Use

```bash
python3 scripts/analyze.py my-video.mp4
```

```
length          35.43s
pauses found    35
cut points      20  ->  [1.68, 2.91, 4.79, 7.13, 8.94, 10.87, ...]

prompt written  my-video_prompt.txt
timings         my-video_prompt.json
```

Then open a platform that runs **Seedance 2.0**, upload *the same video file*,
paste `my-video_prompt.txt`, generate.

### Options

```
--styles      studio,whiteboard,neon,pixel      worlds to cycle through
--min-block   1.0                               shortest block, seconds
--floor       -34                               dBFS treated as silence
--out         <video>_prompt.txt                output path
```

Styles: `studio whiteboard neon pixel ink clay cyberpunk bricks comic white space`

## Filming the source take

- Phone is fine. **Mount it.** Handheld defeats the whole thing — the model is
  adding camera movement to your frame, and if you already moved, the two
  motions fight.
- Vertical 9:16, subject centred.
- One continuous take. Around 15 seconds is where it holds up best.

## Known limits

- It writes the prompt; it does not render. You still need a Seedance 2.0
  platform.
- Video models garble on-screen text, Chinese especially, so the prompt forbids
  text in frame. Add subtitles in post.
- The person can drift slightly between blocks. If you attach a reference
  photo, use exactly one clean front-facing shot — several angles read as
  several people.
- Output length can come back slightly different from the source. Check before
  syncing audio back.

## How the cut points are found

1. Decode to 16 kHz mono, measure RMS every 10 ms.
2. Anything under `--floor` dBFS for at least 70 ms is a pause.
3. Take the midpoint of each pause; drop any that lands closer than
   `--min-block` to the previous cut, or too near either end.

Deliberately no speech recognition. Pauses are a loudness question, not a
language question — which also means it does not care what language you speak.

## Credits

Built by [LL Station](https://instagram.com/ll_station_ll) while making a reel
about this exact problem. MIT licensed.
