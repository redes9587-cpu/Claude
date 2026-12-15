# Mindset race: a Claude Code skill

Make the "four mindsets, one challenge" Short: four labelled stick figures (MOTIVATION, DISCIPLINE, OBSESSION,
MADNESS) take on the same challenge in four stacked lanes and drop out one by one until one is left, ending on
"WHICH ONE ARE YOU?". You name the challenge (or ask Claude to pick one); Claude writes the race, checks every beat as
a still, renders the whole thing and hands you a finished 1080x1920 MP4.

- Everything on screen is drawn in code: no AI images, no footage, no stock pictures.
- Free tools only: Python, Google Chrome or Microsoft Edge (runs headless, no window), ffmpeg (comes with a Python
  package). No account, no key, no paid service. Claude installs what's missing.
- Music and sound effects are files you bring (`mindset-race/sounds/README.md`); without them you get a silent video.

## Install

1. Copy the `mindset-race` folder into `~/.claude/skills/` (so you have `~/.claude/skills/mindset-race/SKILL.md`).
2. Open Claude Code in any folder and say: **"make a mindset race: who crosses the ice?"** (or "give me 3 mindset
   race challenges").

The first time, Claude runs `scripts/setup.py`, which checks for Python packages, a browser and ffmpeg and installs
the missing Python packages if you agree.

## What's inside

```
mindset-race/
  SKILL.md                the steps Claude follows
  reference/look.md       the look and the pacing, measured
  reference/story_format.md  every key in story.json: actions, effects, props, sets
  renderer/               figure.js (the stick figure and its 40 actions), sets.js (scenes, grounds, props,
                          weather), engine.js (lanes, camera, text, effects)
  scripts/                setup, new_story, plan, render, sound, encode, check
  fonts/                  Oswald (SIL Open Font License, OFL.txt)
  sounds/README.md        which sound files to bring and how they're named
  examples/thin_ice/      a finished story: WHO CROSSES THE ICE?
```

## By hand

```
python mindset-race/scripts/setup.py --install
python mindset-race/scripts/new_story.py my_race --title "WHO REACHES THE ^TOP?^" --set night
python mindset-race/scripts/plan.py my_race
python mindset-race/scripts/render.py my_race beats
python mindset-race/scripts/render.py my_race frames
python mindset-race/scripts/sound.py my_race
python mindset-race/scripts/encode.py my_race
python mindset-race/scripts/check.py my_race
```

MIT licence (LICENSE). Fonts under the SIL Open Font License (mindset-race/fonts/OFL.txt).
