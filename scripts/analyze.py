#!/usr/bin/env python3
"""Turn one locked-off talking-head clip into a Seedance video-to-video prompt.

What it does, end to end:
  1. pulls the audio out of your video
  2. measures loudness every 10 ms and finds the real silences (your breaths)
  3. keeps only the pauses that are far enough apart to be usable cut points
  4. writes the full prompt, with the timecodes already filled in

Usage:
    python3 analyze.py my-video.mp4
    python3 analyze.py my-video.mp4 --styles neon,whiteboard,pixel --out prompt.txt

Requires ffmpeg on PATH. Nothing else — no API key, no model download.
"""
import argparse
import json
import os
import subprocess
import sys

# ── style presets ────────────────────────────────────────────────────────────
# Keep each one short. Long descriptions make the model feel free to improvise,
# and the first thing it improvises is the person's face.
STYLES = {
    "studio":     "a dark cinematic studio with deep teal rim light",
    "whiteboard": "a hand-drawn whiteboard sketch world: black marker line "
                  "drawings, paper texture",
    "neon":       "a futuristic neon studio: floating holographic panels, "
                  "magenta and blue volumetric light, glowing grid floor",
    "pixel":      "a retro 8-bit pixel-art room, chunky pixel furniture, scanlines",
    "ink":        "a Chinese ink-wash painting, black ink bamboo bleeding into "
                  "rice paper",
    "clay":       "a handmade claymation set, lumpy plasticine, visible thumbprints",
    "cyberpunk":  "a rain-soaked neon alley at night, wet reflective ground, steam",
    "bricks":     "a world built from toy plastic bricks, studded walls, "
                  "primary colours",
    "comic":      "a printed comic-book panel, bold ink outlines, halftone dots",
    "white":      "a pure white infinite cyclorama, soft studio light, one crisp shadow",
    "space":      "a spacecraft observation deck, huge window onto stars and a nebula",
}

MOVES = [
    "Whip the camera forward into a tight close-up on his face.",
    "Whip the camera in an orbital sweep to the right.",
    "Whip the camera down to a low hero angle.",
    "Whip the camera back and up into a wide overhead three-quarter view.",
    "Whip the camera in a fast arc to the left, ending in profile.",
    "Whip the camera in to a tight over-the-shoulder framing.",
]


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def duration_of(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", path]).stdout.decode()
    return float(out.strip())


def loudness_curve(path, hop_ms=10, sr=16000):
    """dBFS every hop_ms. Pure ffmpeg + stdlib, no numpy required."""
    import array
    import math
    raw = run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
               "-ar", str(sr), "-f", "s16le", "-"]).stdout
    pcm = array.array("h")
    pcm.frombytes(raw[:len(raw) // 2 * 2])
    hop = sr * hop_ms // 1000
    out = []
    for i in range(len(pcm) // hop):
        chunk = pcm[i * hop:(i + 1) * hop]
        acc = 0.0
        for s in chunk:
            v = s / 32768.0
            acc += v * v
        out.append(10.0 * math.log10(acc / len(chunk) + 1e-12))
    return out, hop_ms / 1000.0


def find_pauses(db, step, floor_db=-34.0, min_len=0.07):
    """Silence runs quieter than floor_db and at least min_len long."""
    runs, i, n = [], 0, len(db)
    need = max(1, int(min_len / step))
    while i < n:
        if db[i] < floor_db:
            j = i
            while j < n and db[j] < floor_db:
                j += 1
            if (j - i) >= need:
                runs.append((i * step, j * step))
            i = j
        else:
            i += 1
    return runs


def pick_cuts(pauses, total, min_block=1.0, max_block=4.5):
    """Choose cut points: the middle of a pause, never closer than min_block
    apart. If a stretch of speech runs longer than max_block with no pause in
    it, we leave it alone — a cut with no breath under it is what makes the
    edit feel arbitrary."""
    cuts, last = [], 0.0
    for a, b in pauses:
        t = round((a + b) / 2.0, 2)
        if t - last >= min_block and (total - t) >= min_block:
            cuts.append(t)
            last = t
    return cuts


def build_prompt(cuts, total, styles):
    blocks, prev = [], 0.0
    lines = [
        "Use the uploaded video as the source. Video timing must be exactly "
        "the same as original video.",
        "",
        "Preserve the person completely: same face, same identity, same "
        "expression, same hairstyle, same clothing, same body proportions, "
        "same performance and lip sync exactly as in the original footage. Do "
        "not replace, redesign or hallucinate the person. The man is the "
        "constant; only the world around him changes.",
        "",
        "The environment around him transforms into a different visual style "
        "for each block, while he stays photoreal and unchanged. Each "
        "transformation happens instantly on a fast motion-blurred camera "
        "whip, never as a dissolve. Within a block the style stays locked and "
        "stable.",
        "",
        "Camera movement is extremely fast. Each transition takes only a split "
        "second, snapping to the new viewpoint before immediately locking into "
        "a perfectly stable frame.",
        "",
        "Follow this timeline:",
        "",
        f"From [0s] to [{cuts[0] if cuts else total}s]",
        "Original room, original camera position, completely still.",
        "",
    ]
    for i, start in enumerate(cuts):
        end = cuts[i + 1] if i + 1 < len(cuts) else total
        move = MOVES[i % len(MOVES)]
        style = STYLES[styles[i % len(styles)]]
        lines += [f"From [{start}s] to [{round(end, 2)}s]",
                  f"{move} The world becomes {style}. He stays photoreal. "
                  f"Hold still.", ""]
        blocks.append((start, end))
    lines += [
        "Important requirements:",
        "",
        "* The man himself never changes - face, skin, hair, clothing and "
        "performance stay exactly as the source.",
        "* Preserve perfect lip sync throughout.",
        "* Only the environment behind and around him changes style.",
        "* Style changes land exactly on the camera whips, never mid-block.",
        "* No hard cuts to different scenes; every transition is a visible "
        "motion-blurred camera move.",
        "* ABSOLUTELY NO TEXT anywhere in the frame.",
        "* No title cards.",
    ]
    return "\n".join(lines), blocks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--styles", default="studio,whiteboard,neon,pixel",
                    help="comma separated, from: " + ", ".join(STYLES))
    ap.add_argument("--min-block", type=float, default=1.0,
                    help="shortest allowed block, seconds")
    ap.add_argument("--floor", type=float, default=-34.0,
                    help="dBFS below which we call it silence")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    if not os.path.exists(a.video):
        sys.exit(f"no such file: {a.video}")
    styles = [s.strip() for s in a.styles.split(",") if s.strip()]
    bad = [s for s in styles if s not in STYLES]
    if bad:
        sys.exit(f"unknown style(s): {', '.join(bad)}\navailable: "
                 + ", ".join(STYLES))

    total = round(duration_of(a.video), 2)
    db, step = loudness_curve(a.video)
    pauses = find_pauses(db, step, a.floor)
    cuts = pick_cuts(pauses, total, a.min_block)

    print(f"length          {total}s")
    print(f"pauses found    {len(pauses)}")
    print(f"cut points      {len(cuts)}  ->  {cuts}")
    if not cuts:
        print("\nNo usable pauses. Either the take has no breaths in it, or the "
              "room tone is loud enough to mask them — try --floor -30.")

    prompt, blocks = build_prompt(cuts, total, styles)
    out = a.out or (os.path.splitext(a.video)[0] + "_prompt.txt")
    with open(out, "w") as f:
        f.write(prompt + "\n")

    side = os.path.splitext(out)[0] + ".json"
    with open(side, "w") as f:
        json.dump({"video": a.video, "duration": total, "cuts": cuts,
                   "blocks": blocks, "styles": styles}, f, indent=2)

    print(f"\nprompt written  {out}")
    print(f"timings         {side}")
    print("\nNext: open your Seedance 2.0 platform, upload the SAME video, "
          "paste the prompt, generate.")


if __name__ == "__main__":
    main()
