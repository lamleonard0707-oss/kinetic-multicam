---
name: kinetic-multicam
description: Turn one locked-off talking-head clip into a Seedance video-to-video prompt with camera moves cut on the speaker's own breath pauses. Use when someone has a single static take and wants it to look like it was shot on several cameras, or asks to add camera movement / changing background worlds to an existing video.
---

# Kinetic multicam

One person, one phone, one take, camera never moves. This turns that into a
prompt that makes the camera fly and the world change style — while the person,
their clothes, their voice and their lip sync stay exactly as shot.

## When to use this

- "I filmed one take, make it look like multiple cameras"
- "Add camera movement to this video"
- "Make the background change style every few seconds"

## What it does not do

It does not generate the video. It produces the prompt and the timings; the
user pastes both into a Seedance 2.0 platform along with their original file.
Say so plainly — do not imply this skill renders anything.

## Requirements

`ffmpeg` and `ffprobe` on PATH. That is the whole list. No model download, no
API key, no GPU.

## How to run it

```bash
python3 scripts/analyze.py THEIR_VIDEO.mp4
```

Useful flags:

| flag | default | what it's for |
|---|---|---|
| `--styles` | `studio,whiteboard,neon,pixel` | which worlds to cycle through |
| `--min-block` | `1.0` | shortest allowed block in seconds |
| `--floor` | `-34` | dBFS below which we call it silence |
| `--out` | `<video>_prompt.txt` | where to write the prompt |

Available styles: `studio whiteboard neon pixel ink clay cyberpunk bricks
comic white space`

It writes two files — the prompt, and a `.json` with the cut times so you can
line up subtitles or sound later.

## The idea worth explaining to the user

The cuts land on the speaker's **breath pauses**, measured from the audio. Cut
inside a sentence and the viewer feels the edit as an interruption; cut where
the speaker was already pausing and the same edit reads as natural. Nobody eyeballs
timings to 0.01s — that is the part worth handing to a machine.

## Reading the output

- **`cut points 0` and a warning** — the take has no measurable pauses, or room
  tone is masking them. Try `--floor -30`. If it still finds nothing, the take
  is likely one continuous unbroken sentence; there is no honest place to cut.
- **Cuts clustered too tightly** — raise `--min-block`.
- The first block is always "original room, camera still". Leave it. It gives
  the viewer a moment to register the person before the world starts moving.

## Things that go wrong, and why

1. **The person drifts into someone else.** The prompt locks identity in three
   separate places. Do not trim those sentences to make the prompt shorter.
2. **Text in frame comes out garbled**, Chinese especially. The prompt bans all
   on-screen text for this reason — add subtitles afterwards, where you control
   the font and can fix a typo without regenerating.
3. **Adding an identity reference photo?** Exactly one, clean, front-facing.
   Several angles get read as several different people and make drift worse.
4. **Output length can differ from the source.** Check before you marry it back
   to the original audio.
5. **The model will generate its own audio.** Turn that off if you want the
   original voice.
6. **Change one thing at a time.** Rewrite three sentences at once and you
   cannot tell which one caused the regression.

## Style lines are short on purpose

Every preset is one clause. The more adjectives you stack, the more the model
treats the shot as an invitation to improvise, and the first thing it improvises
is the face. If you add your own style, keep it to one clause.
