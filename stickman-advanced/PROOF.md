# Proof: what was made with this kit, and what is still untested

## The example video
"The Shoemaker Who Robbed a Town Hall" (Wilhelm Voigt, the Captain of Koepenick, 1906) was made with this kit. Its
inputs are in `examples/shoemaker/`: the script, the fact sources, the cast, the word timing, the captions and the
full scene (`scene.py`).

How it was made:
- The story, script, voice, word timing and captions come from a fresh Claude Code run of the first version of this
  guide (Stickman Studio). They were kept unchanged.
- The picture was rebuilt on this kit: new sets, the v2 camera, dissolves and the finish grade.
- This was not a fresh run from this guide alone. No fresh Claude Code session has made a video from `CLAUDE.md` yet.

## The scene in this zip (from its `edit.json`)
- 1,880 frames at 30 fps, 32 shots, all with the v2 camera (`Cam`).
- 31 edits: 23 dissolves of 8 frames, 6 hard cuts where the script punches, and 2 whip pans.
- Longest shot 4.07 s, shortest 0.76 s.
- Nine sets 1,000 m apart: the town hall square, the mayor's office, a secondhand shop, the barracks street, a
  shooting range, the train line, a Berlin street, the Kaiser's palace room and a fair.
- Light: `golden_hour` on 22 shots, `interior` on 7, `golden_low` on 2 and `dusk2` on 1.
- 184 handle frames for the dissolves.

## check.py on an earlier render of the same story
`kit/check.py` passed on the first full render (sunny light, before the critic round and the final pass):

| check | result |
|---|---|
| size and length | 1080x1920, 62.67 s |
| voice | Kokoro, 227 words, 219 words a minute |
| loudness | -13.9 LUFS, true peak -1.3 dBFS |
| hard cuts counted from colour change | 31, longest shot 4.6 s |
| verdict | PASS |

## What two fresh critics said
Two critics, each fresh and blind to how it was made, scored two earlier versions against the best channel in this
format. 10 = can't tell them apart, 5 = clearly a cheaper channel.

| | first full render | after the critic round |
|---|---|---|
| Set detail | 4 | 3.5 |
| Depth and 3D feel | 4 | 4 |
| Camera | 4 | 5 |
| Light | 4 | 4.5 |
| Character finish | 6 | 5.5 |
| Overall (same tier?) | 4 | 4 |

Different critics scored the two columns, so read them as two honest opinions, not a measured change. Both said: not
the same tier yet. Both found the rooms closest and the streets furthest off.

What the critic round fixed:
- same-person dissolves became hard cuts;
- a whip that smeared a soldier now pans away from him;
- smeared cobbles in low street shots got less background blur;
- the notice-board shot keeps Voigt in frame;
- the statue got a plinth and bronze;
- the palace room was toned down.

## The final pass
After that, the scene got:
- hand-painted materials instead of photo textures;
- matte two-tone bodies;
- fuller house fronts and lit windows;
- golden-hour light on every exterior, with distance haze;
- skylines, ground litter and ink outlines;
- 22 more townsfolk in groups on the 1906 town square, and groups on three other sets;
- props close to the lens;
- bigger crane and orbit moves.

A fresh critic then watched the finished video next to the same channel and scored it on the same scale:

| | the final video |
|---|---|
| Set detail | 5 |
| Depth and 3D feel | 6 |
| Camera | 5 |
| Light | 6 |
| Character finish | 6 |
| Overall (same tier?) | 5 |

The verdict: better than before, and still clearly the cheaper tier. Before the full render, two fresh critics
scored stills of this pass next to the channel's frames and gave 3 and 4 overall.

What the video critic still found wrong:
- six moments look broken on a frame-by-frame watch (at about 2 s, 6.5 s, 29 s, 40 s, 44 s and 51.5 s): two dissolves in a row ghost Voigt's face, a whip blurs a wall, and one line names Voigt while the shot shows the mayor;
- too many dissolves;
- no drawn lines inside shapes, only around them;
- the same light for the whole minute;
- box-like props (the train, the coat, the boots).

## Render times (RTX 3070 8 GB)
- First full render: 1,880 frames in 52.5 min (1.68 s a frame).
- Dissolve handles: 208 frames in 13 min.
- `finish.py` (dissolves, grade, captions, sound): 12.5 min.
- The final pass renders slower: its 1,880 frames took 88 min, about 2.8 s a frame.
- Fixing a few shots takes about 10 to 30 min for the frames and their handles.

## Not done yet
- No fresh run from this guide alone.
- The scores above come from side-by-side critics, not from the 8-row rater in `rater/`.
- Tested on one PC (Windows, RTX 3070, Blender 5.2).
