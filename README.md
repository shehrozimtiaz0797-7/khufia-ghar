# Days Left (channel formerly "Khufia Ghar")

English animated survival-story Shorts: "You have N days and $X to survive ...". Flat 2D cartoon cut-away house,
countdown + budget HUD, step checklist, word-by-word captions, twist and a choice question at the end.
Everything is original and free: art, music and sound effects are made in code; voice is the free Microsoft Edge voice;
stories are written by Gemini (free tier); compute is GitHub Actions.

## Daily automation (`.github/workflows/daily.yml`)
- Runs every day at 06:07 Malaysia time and makes 3 videos in parallel (about 4 minutes).
- Each slot gets a different topic (rotation of 45 disaster ideas, never repeating the last 40 used).
- Uploaded as private with a scheduled publish time: **00:30, 02:50, 05:00 Malaysia** (same as Empire Maps).
- Stories and a history (`dl-history.json`) are saved on the `episodes` branch.
- Manual test: run the workflow with `upload=false`; the videos are then saved on the `episodes` branch for review.

## Files (`sim/`)
- `gen.py` Gemini writes the story JSON (segments, cameras, props, effects, spends, days); it is validated and repaired.
- `voice.py` narration with word timings (Edge TTS, en-US-AndrewNeural).
- `sim.py` renders the video (house, family, 21 props, effects: snow, night, heat, flood, rain, lightning, fire, ash, swarm, zombies, UFO).
- `mix.py` voice + original music + sound effects, loudness -14 LUFS.
- `upload.py` YouTube upload with publishAt.

## Older Urdu 3D pipeline (stopped)
`scene.py`, `story.py`, `compose.py`, `episode.yml`: Blender 3D test. The owner did not like the result, so it is not used.

## Change log
- 2026-12-06: Blender 3D Urdu test (rejected by owner). Switched to the 2D "simulation story" format, channel renamed to Days Left.
  Built prop library + effects, Gemini story writer with checks, daily workflow with scheduled uploads.
  First 3 uploads: Giant Spider Swarm (00:30 MY), Mega Tsunami (02:50), Month-Long Sandstorm (05:00), 7 Dec.
