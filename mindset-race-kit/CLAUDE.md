# Working in this kit

- The skill is `mindset-race/SKILL.md`; follow it step by step. Story folders live in the user's folder, never
  inside the skill folder.
- Making a video: change only the story folder (story.json, music.mp3, sounds/). If the kit can't do something the
  story needs, get close with what it has (see `reference/story_format.md`) and tell the user what was missing.
- Improving the kit (only when the user asks for it): fix the renderer or scripts when something looks wrong in
  every video, and update `reference/story_format.md` with it. Never paint over a rendered frame by hand.
- Headless only: the scripts start Chrome or Edge headless. Don't open windows or play sound.
- Everything on screen is drawn in code. No downloaded pictures, no AI images, no game, cartoon or brand
  characters, no logos, no real people. Cartoon falls only: no blood or injuries.
- Fonts in `fonts/` are under the SIL Open Font License; keep `OFL.txt` with them.
