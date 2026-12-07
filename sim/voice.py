"""Narration with word timings (free Microsoft Edge voice) -> timing.json + audio/segNN.wav.
Usage: python voice.py story.json timing.json [voice]"""
import asyncio, json, sys, os, subprocess, wave

import edge_tts

story = json.load(open(sys.argv[1]))
out = sys.argv[2]
VOICE = sys.argv[3] if len(sys.argv) > 3 else "en-US-AndrewNeural"
os.makedirs("audio", exist_ok=True)


async def speak(text, path):
    try:
        com = edge_tts.Communicate(text, VOICE, rate="+12%", boundary="WordBoundary")
    except TypeError:  # older edge-tts: word boundaries are the default
        com = edge_tts.Communicate(text, VOICE, rate="+12%")
    audio, words = bytearray(), []
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"w": ch["text"], "t": round(ch["offset"] / 1e7, 3), "d": round(ch["duration"] / 1e7, 3)})
    open(path + ".mp3", "wb").write(audio)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".mp3", "-ac", "1", "-ar", "44100", path], check=True)
    with wave.open(path) as w:
        dur = w.getnframes() / w.getframerate()
    if not words:  # no boundaries returned: spread words evenly
        ws = text.split()
        words = [{"w": x, "t": round(i * dur / len(ws), 3), "d": round(dur / len(ws), 3)} for i, x in enumerate(ws)]
    return dur, words


async def main():
    segs = []
    for i, s in enumerate(story["segments"]):
        p = f"audio/seg{i:02d}.wav"
        for attempt in range(6):  # the free voice service sometimes drops a request; wait and try again
            try:
                dur, words = await speak(s["text"], p)
                break
            except Exception as e:
                if attempt == 5:
                    raise
                print("voice retry", attempt + 1, type(e).__name__)
                await asyncio.sleep(5 * (attempt + 1))
        segs.append({"dur": round(dur, 3), "words": words, "audio": p})
        print(i, round(dur, 2), len(words), s["text"][:60])
    json.dump({"voice": VOICE, "segments": segs}, open(out, "w"), indent=1)
    print("total", round(sum(x["dur"] for x in segs), 1))

asyncio.run(main())
