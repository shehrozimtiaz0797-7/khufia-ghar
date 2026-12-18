"""Voice every segment of a horror story with a free Edge voice. usage: python hvoice.py story.json out_dir"""
import asyncio, json, os, sys
import edge_tts

story = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
voice = story.get("voice", "en-US-AndrewNeural")

async def main():
    for i, s in enumerate(story["segments"]):
        for k in range(4):
            try:
                await edge_tts.Communicate(s["text"], voice, rate=story.get("rate", "-6%"), pitch=story.get("pitch", "-3Hz")).save(f"{out}/s{i}.mp3")
                break
            except Exception as e:
                print("retry", i, e); await asyncio.sleep(5 * (k + 1))
        else:
            raise SystemExit(f"voice failed for segment {i}")
asyncio.run(main())
print("voiced", len(story["segments"]), "segments with", voice)
