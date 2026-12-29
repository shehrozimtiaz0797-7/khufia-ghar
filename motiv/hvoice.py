"""Voice every segment of a horror story with a free Edge voice. usage: python hvoice.py story.json out_dir
29 Dec 2026: Microsoft closed the connection again and again for some voices (two failed runs). Now every
call has a time limit and 4 tries; when a voice stays off, the WHOLE story is spoken by the next voice, so that it never mixes voices."""
import asyncio, json, os, sys
import edge_tts

story = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
first = story.get("voice", "en-US-AndrewNeural")
OTHERS = ["en-US-ChristopherNeural", "en-US-GuyNeural", "en-US-AndrewNeural", "en-US-EricNeural", "en-US-BrianNeural", "en-GB-RyanNeural"]


async def one(text, voice, f):
    for k in range(4):
        try:
            await asyncio.wait_for(edge_tts.Communicate(text, voice, rate=story.get("rate", "-6%"), pitch=story.get("pitch", "-3Hz")).save(f), 60)
            if os.path.getsize(f) > 1000: return True
        except Exception as e:
            print("retry", voice, k + 1, type(e).__name__, str(e)[:90], flush=True)
        await asyncio.sleep(4 * (k + 1))
    return False


async def main():
    for wait in (0, 60, 150):                       # three rounds over all voices
        await asyncio.sleep(wait)
        for voice in [first] + [v for v in OTHERS if v != first]:
            for i, s in enumerate(story["segments"]):
                if not await one(s["text"], voice, f"{out}/s{i}.mp3"): break
            else: return voice
            print("voice off, next one after", voice, flush=True)
    raise SystemExit("no voice works now")

used = asyncio.run(main())
if used != first: story["voice"] = used; json.dump(story, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print("voiced", len(story["segments"]), "segments with", used)
