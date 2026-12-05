# Khufia Ghar (@khufiaghar)

Daily 3D-animated Urdu story Shorts (mystery + light horror + comedy). Everything is free:
GitHub Actions for compute, Blender (open source) for 3D, Gemini API free tier for story and voice.
Characters, set and music are made from code, so nothing is copied from anyone.

## How one episode is made (`Make episode` workflow)
1. **story** (`story.py`): Gemini writes the episode as a shot list (Urdu line, speaker, action, camera, light).
   Gemini TTS speaks each line (narrator, Guddu, Chacha Bhola have different voices). Silence trimmed, voice slightly sped up.
2. **render** (`scene.py`, 6 machines in parallel): Blender builds the house (living room, stairs, door,
   painting that swings open to a stone tunnel) and the two original dummy characters, animates the shots and
   renders 720x1280 frames with Cycles.
3. **compose** (`compose.py`): Urdu captions with speaker tag, title hook at the start, subscribe end card,
   an original music bed made from code (drone, heartbeat on dark shots, sting on flicker), loudness normalised.
   The video is saved in the `episodes` branch for review. **Nothing is uploaded to YouTube yet.**

## Cast
- **Guddu** (A): blue suit, curious.
- **Chacha Bhola** (B): red suit and hat, gets scared, funny.

## Rules
- No copyrighted music, characters or clips. Family friendly.
- Upload only after the owner approves the first test video; start with 1 video per day.

## Change log
- 2026-12-06: repo created; key check workflow; scene builder + preview stills; full episode pipeline
  (Gemini story + Urdu TTS, 6-way parallel Blender render, captions + original music); model auto-pick
  because gemini-2.5-flash is retired for new keys.
