# CLAUDE.md: make ONE stick-figure story Short, advanced kit (flat cartoon people in full 3D sets, a film camera, free tools only)

You are Claude Code, and this folder is a one-video studio. Follow this file top to bottom. You'll make **one** finished vertical Short, 55 to 66 seconds, in a format that pulls tens of millions of views per video on YouTube Shorts right now:
- one true history story (or one "what if"), told fast by a lively male narrator;
- flat 2D cartoon people (big white round heads, small black faces, bean bodies, thin black limbs, hats) standing inside full 3D sets in warm, low sunlight;
- a camera that never stops moving, a new framing about every 1.4 seconds, soft dissolves between shots, and 1 to 3 words of white caption at a time.

This is the advanced kit. Next to the first version it adds a film camera (`Cam`, built from a frame-by-frame study of top Shorts in this format), full interiors, golden-hour streets, hand-painted surfaces, props close to the lens, dissolves and a finish grade. It costs more render time (section 8), and it still has gaps (section 11).

**Hard rules**
1. **One video.** No series, no "part 2", no channel plan. One video that's as good as the best ones in the format.
2. **Free only.** Blender, Python packages, the Kokoro voice model, a free font, and free CC0 textures and models from Poly Haven and Kenney. Nothing that needs an account, an API key, a card or a login. If something asks for one, stop and use the free path here.
3. **Original.** The style is free to use; other channels' characters, scripts, names and logos are not. Draw your own cast with `kit/chars.py` and write your own story.
4. **True facts only.** Every fact in the script is checked on the web, with the page written into `story/sources.md`. If a fact can't be backed, cut it.
5. **Never paint over problems.** If a frame looks broken, fix the scene and re-render it. Captions don't hide anything.
6. **Headless only, one render at a time.** Blender always runs with `-b` (no window). Nothing in this kit opens a window or plays a sound. Never run two Blender renders at once on one graphics card.

Times below are from a PC with an RTX 3070 (8 GB) and Blender 5.2. Slower GPUs take longer; any GPU or Apple Silicon works.

---

## 1. Setup (once, mostly downloads)

1. This folder already holds everything: `CLAUDE.md` (this file), `kit/`, `examples/shoemaker/`, `rater/`, `README.md`, `PROOF.md` and `LICENSE`. Work inside it. Your video gets its own folder, `story/`.
2. Run `python kit/setup.py` (Mac / Linux: `python3`). It finds or installs everything and writes `kit/env.json`:
   - a Python with `kokoro-onnx soundfile numpy pillow faster-whisper imageio-ffmpeg` (it makes its own venv if needed);
   - Blender 4.2 or newer (it downloads the free portable Blender 5.2 if none is found; on a Mac, install Blender from blender.org first);
   - the Kokoro-82M voice model (Apache-2.0, about 350 MB), the faster-whisper `base.en` model for word times, and the Nunito caption font (OFL).

   **Use Blender 5.2 if you can.** The example was rendered on it. On Blender 4.x the kit still runs, but it skips the distance haze and the in-render colour grade. If `kit/env.json` points at a 4.x Blender, install Blender 5.2 from blender.org and run `python kit/setup.py` again with the `BLENDER` environment variable set to the new `blender` path.
3. Below, `PY` means the `python` path in `kit/env.json` and `BLENDER` means its `blender` path.
4. Fetch the free textures, skies and models (no account, no key):
   ```
   PY kit/assets.py fetch
   PY kit/assets.py kenney
   ```
   - `fetch` gets the Poly Haven starter set (23 textures, 5 skies, 7 small models, about 150 MB) into `~/.cache/stickman-studio/polyhaven/`.
   - `kenney` gets four Kenney model kits (train, nature, furniture and castle, 16 MB in all) into `~/.cache/stickman-studio/kenney/`.
   - Both are CC0 (public domain). `PY kit/assets.py list` shows what's cached, with authors and licences.

   Every download has a fallback: no font means a bold system font, no timing model means estimated word times, and no Kokoro means the computer's own voice (which `check.py` then fails, so fix it). Without the Poly Haven skies, each look is lit by the kit's own painted sky. Without the Kenney kits, `kit_model()` skips its prop and says so. The painted materials (section 6.1) need no downloads at all.
5. Smoke test: copy `examples/shoemaker` to `smoke/`, then run
   ```
   PY kit/chars.py smoke
   BLENDER -b --factory-startup --python kit/render.py -- smoke --stills 4.0,30.5
   ```
   Open `smoke/cast/lineup.jpg` and the two JPGs in `smoke/stills/`. At 4.0 s you should see a line of soldiers, led by a man in a blue captain's uniform, marching across a cobbled square past a red-brick town hall in warm low sun, with glowing windows. At 30.5 s you should see the same man in a mayor's office, pointing at his soldiers, with red drapes, a bright window and a desk lamp. If you do, the kit works. Delete `smoke/` afterwards.

## 2. Pick the story (15 min)

Pitch **8** true stories (or what-ifs), then score each 1 to 5 on these five points:
- **A strange act with a reason.** Someone did something that looks crazy ("sawed gaps into a railroad", "put a ball in a dragon's mouth"), or a rule exists that sounds silly ("soldiers break step on bridges"). The reason is the payoff.
- **A turn.** People doubted, laughed, or ignored it, and then something happened that proved the point.
- **It can be shown with flat people and 3D sets:** streets, squares, rivers, bridges, rooms, halls, fields, ships, walls, towers. Big physical moments (a crack, a fall, a splash, a crowd) beat abstract ones (money, laws, feelings).
- **The facts are checkable** on Wikipedia or a museum, university or newspaper page.
- **It ends on a punch line** you can say in one sentence.

Pick the top one. Then check every fact you plan to use on the web and write `story/sources.md`: a table of each claim, the page, and what the page says. Anything you can't back goes. Don't make up dialogue that changes the facts; one short invented mocking line ("You're wrecking my railroad!") is fine if it's clearly the gist of what happened.

## 3. Write the script (15 min): `story/script.json`

The shape that works, in this order:
1. **Hook, 0 to 3 s, one sentence.** The strange act or the strange rule, said as plain fact. No "did you know", no question, no "in this video".
2. **"You see,"** and the setup: who, where, what's at stake.
3. **The turn starts:** people doubt or mock it, with one short quoted line (give it its own `"voice"` so a second Kokoro voice reads it).
4. **The middle:** short, time-marked steps that build ("Then...", "Weeks later...", "On the hottest day...").
5. **The payoff, the last 15 to 20 s:** what happened, then the mechanism in one plain sentence.
6. **The ending:** the last line is the punch, and the video stops on it. No call to action, no "follow for more".

Rules:
- **198 to 238 words** in total (55 to 66 s at the format's pace). Count them.
- Short, concrete, visual sentences. Lots of "And", "But", "Then", "So". Spell numbers as they're said ("seventy-four", "1831" is fine as a year).
- Every line should give the scene something to show. If a line can't be drawn, rewrite it.
- No dashes, no semicolons, no brackets. Commas and full stops only (Kokoro reads them as pauses).

```json
{"title": "The Shoemaker Who Robbed a Town Hall", "voice": "am_liam+am_puck", "speed": 1.22, "pause": 0.08,
 "lines": [{"text": "In 1906, a broke shoemaker robbed a town hall, and ten real soldiers helped him do it."},
           {"text": "Where is your warrant?", "voice": "bm_george", "speed": 1.1, "who": "mayor"}]}
```
- `voice` `am_liam+am_puck` (a 50/50 mix) is the narrator: a young, lively male storyteller. Don't change it without a reason.
- Quoted lines get their own voice (`bm_george`, `am_michael`, `am_fenrir`, `bm_lewis`; women: `af_heart`, `bf_emma`) and a `who` naming the character who says it.

## 4. Cast (5 min): `story/cast.json` then `PY kit/chars.py story`

Every person is drawn by the kit as flat PNG parts (head, faces, body, arms, legs). Describe them in `story/cast.json`:
```json
{"chars": {"sergeant": {"outfit": "#2c4a30", "trim": "#d8d8d0", "hat": "shako", "hat_color": "#18181c", "plume": "#2c4a30",
                        "hair": "short", "hair_color": "#4a2f1b", "extras": ["cross_straps", "belt", "epaulettes"], "facial": "mustache"}},
 "groups": {"rifleman": {"count": 12, "seed": 4, "base": {"outfit": "#2c4a30", "hat": "shako", "extras": ["cross_straps", "belt"]},
                         "vary": {"hair_color": ["#3b2a1e", "#a8743c"], "facial": ["none", "mustache", "stubble"]}}},
 "crowd": {"count": 18, "seed": 9}}
```
- **Hats:** none flat_cap bowler top_hat shako crown hard_hat police_cap chef beret helmet tricorn straw_hat headscarf.
- **Hair:** none short side_part spiky curly bun long ponytail. **facial:** none mustache beard stubble. **glasses:** true.
- **extras:** buttons belt cross_straps vest tie bowtie apron lab_coat sash collar badge epaulettes dress stripes.
- **height:** 1.0 is an adult (1.6 m); 0.72 is a child.
- **groups** make `name_01` to `name_NN` with small differences (soldiers, workers). **crowd** makes `crowd_01` to `crowd_NN` in mixed bright clothes.
- Main characters must be told apart by hat and outfit colour at phone size. Give the hero the strongest colour.

Open `story/cast/lineup.jpg` and check everyone reads clearly.

## 5. Voice (2 min): `PY kit/voice.py story`

It writes `story/voice.wav` and `story/timing.json` (the start and end of every word). It speeds the narrator up or down once by itself so the whole thing lands at 200 to 225 words a minute. Read its last line: it must say `engine kokoro` and a length of 55 to 66 s. If it's longer, cut words; never push the speed past 1.35.

## 6. Build the scene (the main work): `story/scene.py`

`story/scene.py` starts with `from studio import *` and builds the whole Short in code with `kit/studio.py`. Read the worked example (`examples/shoemaker/scene.py`, section 10) before you write a line, and copy its structure: settings and helpers at the top, then the sets and their people, then the shots, and last the crowds, the props near the lens, the skylines, the ground litter and the line art. It is about 1,600 lines. Most calls in `kit/studio.py` have a docstring: read them.

Every call from the first version of the kit still works the same way. The advanced parts below are opt-in, call by call.

### 6.1 Sets

- **One set per story beat, far apart** (1000 m), so each shot sees only its own set and no set's mountains reach another: `A, B, C = V(0, 0, 0), V(1000, 0, 0), V(0, 1000, 0)`. The example uses 9 sets for 63 s. Sets come back 2 to 3 times.
- **Every outdoor set is a full place:** ground (`terrain`, or raised banks with `box`), something behind (`house_row`, trees, a wall), props in the foreground (`bench`, `barrel`, `crate`, `cart`, `fence`, `lamp_post`, `sign`), ground detail (`scatter` for grass tufts and flowers, `litter()` for leaves, straw, pebbles and paper scraps), and `mountains` plus `clouds` for the sky. `skyline(center)` adds a ring of distant town silhouettes. An empty green plane is the fastest way to look cheap.
- **Fuller streets.** `OPTS["house_extras"] = True` at the top gives every `house` and `house_row` a fuller front: two roof shapes (a front gable, or eaves with dormers), pilasters and cornices, coloured shutters, flower boxes, and on some houses a shop awning and a hanging sign. Turn the camera 30 to 45 degrees off flat facades so streets recede.
- **Golden-hour exteriors.** Shoot outdoor shots with `look="golden_hour"`: a low warm sun, a violet fill so the shade goes violet, peach haze in the distance. `golden_low` is lower and warmer (the example's ending). Add distance haze at the top: `haze(0.34, start=10, depth=90, falloff="LINEAR")`. Make windows and lamps glow like practical lights: `OPTS["win_lit_frac"] = 0.4` lights 40% of plain windows, and `OPTS["win_glow"]` and `OPTS["win_col"]` set how bright and warm they glow. The older `sunny` and `day` looks still work, but they read like flat noon light.
- **Interiors.** A room reads rich when every part of the frame holds something. The builders (search for `def masonry` in `kit/studio.py`): `masonry()` (one bevelled stone per block, arched openings), `plaster()`, `moulding()` (base, chair, crown, cornice), `column()`, `arch()`, `arch_window()`, `rose_window()`, `light_shaft()`, `drapes()`, `curtain()`, `bookcase()`, `fireplace()` with a live `fire()`, `chandelier()`, `sconce()`, `portrait()`, `tile_floor()`, `carpet()`, `panelling()`, `beam_ceiling()`, `banner()`, `papers()`, `desk_set()`, and the hero prop `strongbox()` (iron bands, a gold lock, coins and notes, a lid that opens with a bounce at `open_t`).
  - `kit_model("pottedPlant", at, height=1.3)` places a Kenney prop; `interior_props(center, kinds)` sprinkles several.
  - `MeshBuilder` merges hundreds of small parts into one mesh, each part with its own colour, so a room of 30 to 60 props stays fast.
  - Rooms get their own lights (`light("AREA", ...)`, `light("POINT", ...)`, a `light_shaft()` from each window, `fog()` for real volumetric haze), and their shots use `look="interior"`: muted and warm, with low ambient light, so lamps and windows do the work.
- **Painted surfaces.** Put `use_painted(True)` at the top of the scene. From then on every `M()` of kind brick, stone, cobble, tiles, planks, wood, paint, grass, dirt, sand, rock, fabric or snow is hand-painted: each brick, stone, cobble, tile or plank gets one of three flat tones, with darker mortar lines, bricks about 3x real size, big soft patches, no photo texture and no download. `OPTS["toon"] = True` gives the people matte two-band shading. Call `ink_outlines()` once at the very end of the scene: it draws thin dark line art on building and prop edges. Photo textures (`use_pbr(True)`, `PBR(...)`) still work, but they clash with the drawn people.
- **Props close to the lens.** In about 1 shot in 5, put a crate, barrels, sacks, a lamp post, a bush or a flower box 1 to 4 m in front of the camera, low in a bottom corner. `cam.point(t, dist, sx, sy)` gives the world point at screen position (sx, sy). Show the prop only during its own shot with `show_at(ob, t_on, t_off)`. The example's `fg_put()` and `fg_prop()` do this.
- **The hero object is the most detailed thing in the video.** In the example it's the red-brick town hall with its tower and clock, and inside it the strongbox. Build it from `box`, `cyl`, `ball`, `tube`, `chain` and friends, and group its moving parts (`group([...], at=pivot)`) so you can animate them.
- **Crowds react.** The top Shorts fill a square with 30 to 500 people. The example's `crowd_cluster()` stands townsfolk in small groups that talk, gesture and change faces on the story's key words.
- Colours: saturated and warm outside, muted inside with small hot accents (gold, red, lamp light). Materials have a `kind`: `M("#8a6440", "planks")`, `"wood"`, `"brick"`, `"stone"`, `"cobble"`, `"tiles"`, `"grass"`, `"metal"`, `"gold"`, `"water"`, `"glow"` (with `emit=`).

### 6.2 People

- `p = char("name", at, face=1)` puts a cast member on the ground at `at` (feet), always turned to the camera. `face=1` looks right on screen, `-1` left. `shadow=False` turns off the soft contact shadow under the feet.
- Verbs (times in seconds): `p.walk(t0, t1, to, hz=1.3, phase=None)`, `p.march(t0, t1)` (steps on the spot), `p.move(t0, t1, to, kind="in")` (slides or falls), `p.bounce(t0, t1, amp, hz, axis)`, `p.turn(t, face)`, `p.expr(t, "shocked")`, `p.say(t0, t1)` (mouth flaps on the words), `p.gesture(t0, t1, "point")`, `p.tilt(t0, t1, deg)`, `p.gag(t0, t1, "steam")`, `p.hide(t)`, `p.show(t)`.
- **Expressions:** neutral happy grin smug angry shocked worried sad laugh sleep determined whistle dizzy. **Gestures:** point raise wave shrug hips hold scratch fist facepalm reach salute cover. **Gags:** steam sweat question exclaim zzz stars sparkle heart notes cross. Use gags sparingly: next to rich sets they can read as stickers.
- A walk covers about 1.2 m a second. People marching together get `phase=0.0` so they step as one; a crowd gets random `hz` and `phase`.
- **Every face changes on its key word.** Shock on the crack, a grin on the joke, anger on the mocking line. Static faces read as cheap.
- The same cast member can appear in two sets: call `char()` twice.

### 6.3 Timing: tie everything to the words

- `T.at("word")` is when a word starts, `T.end("word")` when it ends, `T.line(i)` the start and end of line i, `T.dur` the video length.
- **A word said more than once needs `after=`** (the first time it's said after that many seconds): `T.at("Every", after=37)`. The kit stops with an error rather than guess, because a wrong guess silently puts a shot 10 seconds early.
- The example's own helper is safer still: `W(i, "word")` is the start of a word inside script line i, and `W(i, "word", 2)` the second time it's said there. Copy it from `examples/shoemaker/scene.py`.
- Every line gets at least one event that lands on its key word: a face change, a gesture, a prop moving, a splash.
- Prop helpers: `key_move(ob, t0, t1, to=..., rot=(x, y, z), kind="in")`, `pop_in(ob, t)`, `show_at(ob, t_on, t_off)`, `wobble(...)`, `prop_bounce(ob, t0, t1, amp, hz, axis)` (give people standing on it the same numbers in `p.bounce`), `splash(at, t, size)`.

### 6.4 Camera: `Cam(...)`, always moving, soft dissolves

The camera is built from a frame-by-frame study of three top Shorts in this format. Every default is a named constant at the top of the camera section of `kit/studio.py` (search for `class Cam`), so you rarely pass numbers. What the study found, and what `Cam` does by default:
- **A very wide lens, close to the people.** 12 to 18 mm on the kit's 24 mm tall sensor (`LENS_FOR`: 15 mm for a medium shot), with the camera about 2 m from a person in a medium shot (`DIST_FOR`).
- **Snap, then creep.** A move starts fast and settles. Each beat lasts about 1.4 s (`BEAT`) with a bell-shaped speed, the next beat starts when 85% of the last has passed, and an always-on creep (a 7% a second push, `CREEP`) keeps the camera from ever parking.
- **Dissolves while the camera keeps moving.** 48 of 53 edits in the study were 8-frame cross-dissolves over cameras that were still moving. `Cam` starts with an 8-frame dissolve by default (`DISSOLVE`). Hard cuts only where the script punches.
- **Something in the foreground in about 1 shot in 5** (see "Props close to the lens" in 6.1).
- **Background blur that follows the distance.** Close shots blur the background hard (36 px for a close-up, 46 for a macro), wides barely (7 px), set shots not at all (`BLUR_FOR`, `BLUR_BY_DIST`). The f-stop is worked out frame by frame, so a push gets blurrier.

**One shot:**
```python
c = Cam(t0, t1, at, yaw=0, size="medium", height="eye", look="golden_hour")
```
- `at`: a character (the camera aims at it; `height` picks where on the body) or a point.
- `size`: `macro` `cu` `mcu` `medium` `full` `wide` `set`. Sets the distance, the lens and the background blur.
- `height`: `low` `chest` `eye` `high` `top`. Sets the camera height and pitch.
- `yaw`: where the camera stands around the aim point. 0 puts it south of the target looking north, 90 east.
- `dist`, `pitch`, `lens`, `z` (aim height in metres) and `screen=(x, y)` (where the aim point sits in frame, default `(0.5, 0.45)`) override the presets.
- `blur` sets the background blur in px; `fstop` fixes the f-stop instead; `focus` is a character or a point.
- `into`: how this shot starts. `"dissolve"` (default, 8 frames), `"calm"` (11 frames), `"cut"`, or a number of frames.
- `creep`: `"auto"` (default), `None`, or `dict(orbit=3)`. Also `look`, `roll` and `name`.

**Beats.** Chain them: `Cam(...).push().arc(-14)`. Each takes `dur=`, `at=` and `shape=`.
- `push(amount)` / `pull(amount)`: dolly in / out.
- `orbit(deg)` / `arc(deg)`: circle the aim point, slow / faster.
- `crane(deg, rise=)`: swing up or down around the aim point; `rise` lifts the aim point too.
- `track(m)`: slide sideways with the aim point, like a camera on rails beside the action.
- `rise(m)`, `fly(m)`, `pan(deg)`, `tilt(deg)`, `roll_to(deg)`.
- `move(push=, pull=, x=, y=, z=, yaw=, pitch=, pan=, tilt=, roll=)`: any mix in one beat.
- `hook()`: the opening push of the video (the distance falls to about 1/2.3 in 0.7 s).
- `snap(**deltas)`: full speed after two frames, then a long settle.
- `whip(deg)`: a whip pan out of this shot. The cut to the next shot hides in the middle of the blur, and the next shot lands with a 0.4 s tail.
- `shake(at)`: an impact shake on a hit.
- `follow(char, lag=)`: keep aiming at a walking (or riding) character.
- `creep(push=, orbit=, ...)`: replace the always-on drift.
- `point(t, dist, sx, sy)`: a world point just in front of the lens, for a foreground prop.
- Shapes: `"bell"` (default), `"snap"`, `"build"`, `"ease"`, `"linear"`, and `"tail"` (fast in, slow out).

Two shots from the example (the hook, then shot 16: one shot, three beats):
```python
c1 = Cam(0.0, W(0, "town"), hv, size="full", height="chest", yaw=25, dist=2.8, pitch=-4, screen=(0.5, 0.52),
         look="golden_hour", name="hook").follow(hv).hook(0.9).arc(-12)
c16 = Cam(W(7, "Where"), W(9, "Then"), OF + V(0.3, 1.5, 1.35), size="mcu", height="chest", yaw=-10, dist=1.5,
          into="cut", look="interior", name="warrant")
c16.move(at=W(8, "Voigt") - 0.45, dur=1.85, x=-1.9, y=-1.15, z=-0.05, yaw=55, pull=1.4)   # swing to Voigt and his soldiers
c16.move(at=W(8, "That") - 0.1, dur=1.0, x=0.3, y=-0.25, yaw=-15, push=0.9)              # push in on him
```

**Rules for dissolves.** A dissolve shows both shots for a few frames, so:
- A person who enters on a dissolve shows 6 frames early and leaves 6 frames late. The example's `window_vis()` does this.
- A jump in place (a teleport) only on a hard cut or a whip. Inside a dissolve the person walks instead. The example's `tele()` puts the jump exactly on a cut.
- Never dissolve between two framings of the same person: for 8 frames he shows twice. Hard-cut those, or change the angle by more than 30 degrees.
- Put hard cuts (`into="cut"`) where the script punches. The example has 23 dissolves, 6 hard cuts and 2 whips.

**More rules from the example's fix rounds:**
- A low or high camera on a street wants `blur=6` or less, or the ground just under the lens smears.
- A camera that follows a walker stays at chest or eye height.
- Give each set one big move: a crane reveal or a 30 to 60 degree orbit, fast in and slow out (`shape="tail"`).
- Shots must cover 0 to `T.dur` with no gaps (the render warns about gaps). Cut on the words: `Cam(T.at("crack"), T.at("An"), ...)`.
- The first version's `shot(t0, t1, target, yaw=(a, b), ...)` still works, and old and new shots can sit in one scene. Its edits are hard cuts unless you pass `into="dissolve"`.
- `look`: `golden_hour`, `golden_low`, `interior`, `dusk2`, `sunny`, `sunny_gold`, and the first version's `day`, `golden`, `dusk`, `night`, `overcast`, `indoor`. Night shots need practical lights (`lamp_post(..., lit=True)`, glow bulbs, a `light("POINT", ...)`). A scene can add its own: `LOOKS["sunny_deep"] = dict(LOOKS["sunny"], world=0.92, sun=4.7)`.

### 6.5 Look rules (each one cost a fix in our test runs)

- **Check where the camera is.** A camera inside a wall, a booth or a hill shows one flat colour. Look at the stills; if one is a single colour, move the camera or the prop.
- **Keep people out of props.** Feet go on the floor: on a deck, a road or a square, give `at` the floor's height (the example's squares sit at `Z = 0.06`).
- **Distances with the wide lens:** 0.6 to 1.2 m for a close-up, 1.6 to 2.5 m for a full-body medium, 3.5 to 5 m for a wide on a person, 8 to 30 m for a whole set. A face smaller than a caption letter doesn't read.
- **Keep faces above the captions.** Captions sit about 70% down the frame. Tilt up or raise the camera when a face drifts into the bottom third.
- **Never leave the sky empty:** `mountains()`, `clouds()` and `skyline()` in every outdoor set.
- **The first frame already moves:** the hook shot starts mid-action (people already walking, the camera already pushing in with `hook()`).
- **The finish grade is on by default.** `finish.py` grades every frame before the captions go on: a soft bloom on highlights, warm highlights and cool violet shadows, +10% saturation, a gentle S contrast and a 12% vignette. Stills and rendered frames are a little flatter than the final video. `--grade 0.6` softens the grade and `--no-grade` turns it off.

## 7. Look at stills before rendering anything long (loop until right)

```
BLENDER -b --factory-startup --python kit/render.py -- story --stills auto
```
It renders one half-size still from the middle of every shot into `story/stills/`. A still takes 3 to 6 s after the scene build. Open every one and ask:
- Is the subject the line is about clearly in frame and in focus?
- Is anything inside anything else (a camera in a wall, a person in a prop)?
- Does each set look like a full place, with something behind and something in front?
- Do the faces show the right expression for the line, above the caption band?

Fix the scene and run it again. Use `--stills 12.5,30.2` for exact moments (full size), and check a still just after each cut and in the middle of any fast move: the auto stills only show the middle of each shot. Stills show neither the dissolves nor the finish grade. Don't render the full video until every still is right.

## 8. Render, finish, check (about 2 hours for a full scene, mostly unattended)

1. `BLENDER -b --factory-startup --python kit/render.py -- story` renders every frame to `story/frames/`, each from the shot that owns it. The scene also writes `story/edit.json`: every edit, its kind (dissolve, cut or whip) and its frames. The render is resume-safe: run it again after a crash and it skips the frames already done. Use `--frames 1-300` to render a part. Because done frames are skipped, **delete the old JPGs in `story/frames/` for a range before you re-render it**, or nothing changes. Look at a few rendered frames around the cuts while it runs: mid-shot stills miss fast pans and people walking through the frame.
2. `BLENDER -b --factory-startup --python kit/render.py -- story --handles` renders the other side of every dissolve into `story/frames_h/`: the incoming shot for the 4 frames before each edit and the outgoing shot for the 4 frames after it. Outside its own time each shot keeps moving at the speed it had at the edit, so both pictures move through the blend. It is resume-safe too: when you re-render a range, delete its handle frames in `story/frames_h/` as well, and if you move a cut, delete the handles around it.
3. `PY kit/finish.py story` cross-fades every dissolve (from `edit.json` and `frames_h/`), grades every frame, adds the captions (1 to 3 words, on the spoken word, 70% down the frame) and the voice, and writes `story/final.mp4` (H.264, 1080x1920, 30 fps, -14 LUFS). A dissolve with missing handle frames becomes a hard cut, and finish says so. Options: `--no-grade`, `--grade 0.6`, `--no-dissolves`, `--no-captions`, `--music-db -18`, `--out final.mp4`.
   - **Music (optional):** put your own free music file in `story/` as `music.mp3` (for example from the YouTube Audio Library or Pixabay Music) and run finish again. It sits about 18 dB under the voice and fades at the end. Nothing is generated in code.
4. `PY kit/check.py story` checks size, length, voice engine, pace, loudness, cuts, frozen frames, black frames, flashes and captions. Every FAIL line names its fix. It counts colour changes as cuts, so dissolves show up in its "hard cuts" line. Open `story/check/sheet.jpg`, `hook.jpg` and `ending.jpg`.

**Times on an RTX 3070 (8 GB), one render at a time:**
- The first version of the example took about 80 min end to end: 52.5 min for the 1,880 frames (1.68 s a frame on average, the palace room about 5 s), 13 min for 208 handle frames, and 12.5 min to finish.
- The final version, with painted materials, line art, lit windows, skylines and bigger crowds, took 88 min for the frames alone (about 2.8 s a frame, the palace room about 10 s). Budget about 2 hours for a scene this full.
- Each fix round re-renders only the frames you deleted, plus their handles. The example's fix rounds took about 10 to 30 min each.

## 9. Before you call it done: the rater

1. `PY kit/rater/rate_prep.py story/final.mp4` writes a folder of frames, sheets and numbers.
2. Ask a fresh Claude (a new chat, or a subagent that hasn't seen your work) to rate that folder with `kit/rater/RATER_PROMPT.md`. Don't tell it who made the video.
3. **GOOD** means every row is 7 or more and the total is 60 or more out of 80. If it says WEAK, do its top fix (in `scene.py`, never by painting over), delete those frames from `story/frames/` and `story/frames_h/`, re-render them (`--frames a-b`, then `--handles`), finish, check and rate again. Up to 3 rounds.

## 10. The worked example: "The Shoemaker Who Robbed a Town Hall"

In 1906 Wilhelm Voigt, a broke shoemaker just out of prison, put on a secondhand captain's uniform, took command of ten real soldiers, arrested the mayor of Köpenick and walked off with the town's cash. The files in `examples/shoemaker/` make the example video:
- `script.json`, `cast.json`, `sources.md` (every fact and the page that backs it) and `pitches.md` (the eight pitches and their scores);
- `timing.json` and `captions.json` from the voice take the video used;
- `scene.py`, the whole picture.

To make it, copy the folder to `story/` and run sections 4, 5, 7 and 8 on it. Section 5 makes a new `voice.wav` and rewrites `timing.json`. That's fine: every time in the scene is tied to a word with `W(line, "word")`, so the cuts follow the new take.

Read `scene.py` before you write your own. It shows:
- nine sets 1,000 m apart: the town hall square (the hero object: red brick, a tower, a clock), the mayor's office, a secondhand shop, a barracks street, a shooting range, a train line and station, a Berlin street, the Kaiser's palace room and a fair with a photographer;
- full interiors built with the 6.1 builders, and a strongbox that opens on its word;
- golden-hour exteriors, painted materials, matte people, lit windows, skylines, ground litter and line art;
- 32 shots: 23 dissolves, 6 hard cuts (where the script punches, or where the same person is framed twice) and 2 whips;
- people who enter on a dissolve 6 frames early (`window_vis()`), and jumps hidden by hard cuts (`tele()`);
- props near the lens (`fg_put()`, `fg_prop()`) and crowds that react on the words (`crowd_cluster()`).

## 11. What this still can't do

- **It isn't the top channel's tier yet.** A fresh critic watched the example next to the best channel in this format and gave it 5 out of 10 overall, where 10 means you can't tell them apart. Set detail got 5, depth 6, camera 5, light 6 and character finish 6. The verdict was "clearly the cheaper tier". Two earlier versions, before the painted materials, golden-hour light, fuller streets, matte people and line art, got 4.
- **Hero props need your own work.** In an earlier version the coins read as an orange blob, the receipt as blank paper, the flying newspapers as grey squares and the statue as a living brown man. Model your story's key objects with care, print real text on paper props, and make statues metallic with no face.
- **Framing isn't checked in code.** Nothing stops a speaking person from sliding out of frame, the camera from skimming a wall, or a wall from covering 40% of the frame. Check stills and frames around every fast move yourself.
- **Moves are small by default.** The default beats are gentle glides. The big move in each set is yours to write.
- **Crowds are thin.** The top channel fills squares with 30 to 500 people. The example's busiest set, the town square in 1906, adds 22 townsfolk to the soldiers and the main cast.
- **The ground is plain.** In an earlier version most street shots showed a big plain area of ground in the bottom third. The final pass scatters leaves, straw and pebbles on it (`litter()`), and wide street shots still show a lot of ground.
- **One-frame gags can look like glitches,** like the photographer's flash at the fair in the example.
- **It was tested on one setup:** Windows, an RTX 3070 and Blender 5.2. On Blender 4.x the distance haze and the in-render grade are skipped. No fresh Claude Code run has made a video from this guide alone yet (see `PROOF.md`).

## 12. The kit

| file | what it does |
|---|---|
| `kit/setup.py` | finds or installs the free tools and writes `kit/env.json` |
| `kit/assets.py` | fetches and checks the CC0 textures, skies and models (`fetch`, `kenney`, `list`, `verify`, `add`) |
| `kit/chars.py` | draws the cast from `story/cast.json` into `story/cast/` |
| `kit/voice.py` | the Kokoro narrator and the word times: `story/voice.wav` and `story/timing.json` |
| `kit/studio.py` | the Blender side: looks, materials, sets, interiors, people, `Cam` and `shot` |
| `kit/render.py` | the headless render: `--stills`, `--frames`, `--handles`, `--preview`, `--save` |
| `kit/finish.py` | dissolves, grade, captions, voice, music and the encode |
| `kit/check.py` | the final check and the contact sheets |
| `kit/rater/RATER_PROMPT.md`, `kit/rater/rate_prep.py` | the blind rater (section 9) |
| `examples/shoemaker/` | the worked example (section 10) |
| `rater/` | the same rater at the top level, for rating any Short without the kit |
