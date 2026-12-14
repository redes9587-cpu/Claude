# stickman-advanced: stick-figure story Shorts with Claude, the advanced kit, free

## What you get
- **`CLAUDE.md`:** the guide. Open Claude Code in this folder and it makes one finished 55 to 66 s vertical story Short, in the style of the stick-figure history and "what if" Shorts that pull millions of views per video:
  - flat 2D cartoon people inside full 3D sets: rooms full of props, golden-hour streets, hand-painted brick and stone, props close to the lens;
  - a film camera built from a frame-by-frame study of top Shorts in the format: a very wide lens close to the people, moves that snap and then creep, and soft dissolves while the camera keeps moving;
  - a lively narrator, 1 to 3 words of caption at a time, and a finish grade.
- **`kit/`:** the Blender kit in Python, the free voice, the asset downloader, and the render, finish and check scripts.
- **`examples/shoemaker/`:** the worked example, "The Shoemaker Who Robbed a Town Hall" (1906): the script, every fact with its source, the cast, the word timing and the full scene.
- **`rater/`:** a blind rater (`RATER_PROMPT.md` + `rate_prep.py`). It scores any Short on 8 rows (hook, story, sets, people, motion, captions, voice and sound, pacing) and says GOOD or WEAK. The same files are in `kit/rater/`, which the guide uses.

## Setup
1. Unzip it and open Claude Code in the `stickman-advanced` folder (the one with `CLAUDE.md` in it).
2. Say: *"Make one video. You pick the story."* (or name one).
3. Claude does the rest:
   - finds or installs the free tools: a Python venv, Blender, the Kokoro voice, a timing model, a caption font, and CC0 textures and models;
   - picks a true story and checks every fact on the web into `story/sources.md`;
   - draws the cast and writes the script, the voice and the 3D scene;
   - looks at stills, then renders, captions and checks the video.

You need a **Claude subscription** (for Claude Code) and nothing else: no API keys, no accounts, no paid tools.
- 3D: Blender (EEVEE), headless. Made and tested on Blender 5.2.
- Narrator: Kokoro-82M, which runs on your PC.
- Word timing: faster-whisper.
- Captions: Nunito (OFL).
- Textures, skies and small props: Poly Haven and Kenney, both CC0, downloaded without an account. Without them the kit falls back to its own painted sky and skips those props.
- Music: none is generated. Drop your own free track in as `story/music.mp3` and it's mixed in under the voice.

## How long one video takes (RTX 3070)
| step | time |
|---|---|
| setup | once, mostly downloads (Blender, the voice, about 165 MB of textures and models) |
| story, fact check, script, cast, voice | about 15 to 30 min |
| scene + still checks (Claude writes and looks) | longer than the first version's 45 to 90 min: the example's scene is about 1,600 lines. Not timed on a fresh run yet |
| final render, 1080x1920, 1,880 frames | 88 min for the example's frames (about 2.8 s a frame), unattended |
| dissolve handles (about 200 frames rendered a second time) | 13 min on an earlier version of the example |
| dissolves, grade, captions, sound, encode | about 12.5 min |

## Proof
See `PROOF.md`. In short:
- the example video was made with this kit, from the files in `examples/shoemaker/`;
- its story, script and voice come from a fresh run of the first version of this guide, and its picture was rebuilt on this kit;
- a fresh critic scored the final video 5 out of 10 against the best channel in the format (10 = can't tell them apart), so it is still the cheaper tier; two earlier versions got 4;
- no fresh Claude Code run has made a video from this guide alone yet.

## Credits
The style comes from the stick-figure story Shorts on YouTube. This is an independent rebuild with free tools: the characters, stories, scripts and code are our own, and no other channel's videos, characters or assets are included.
