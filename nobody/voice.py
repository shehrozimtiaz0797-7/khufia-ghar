"""Nobody Leaves: every line in its character's voice (free Microsoft Edge voices) with word timings.
usage: python voice.py story.json work_dir   -> work_dir/timing.json + work_dir/audio/segNN.wav (mono 44.1 kHz)
The school speaker (cast entry with "radio": true) gets a crackly loudspeaker filter."""
import asyncio, json, os, subprocess, sys, wave

import edge_tts

story = json.load(open(sys.argv[1]))
work = sys.argv[2]
os.makedirs(f"{work}/audio", exist_ok=True)
RADIO = ("highpass=f=450,lowpass=f=3200,acompressor=threshold=-20dB:ratio=6,"
         "aecho=0.8:0.6:60|130:0.35|0.2,volume=1.6")


async def speak(text, cast, path):
    kw = dict(rate=cast.get("rate", "+0%"), pitch=cast.get("pitch", "+0Hz"))
    try:
        com = edge_tts.Communicate(text, cast["voice"], boundary="WordBoundary", **kw)
    except TypeError:
        com = edge_tts.Communicate(text, cast["voice"], **kw)
    audio, words = bytearray(), []
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"w": ch["text"], "t": round(ch["offset"] / 1e7, 3), "d": round(ch["duration"] / 1e7, 3)})
    open(path + ".mp3", "wb").write(audio)
    af = ["-af", RADIO] if cast.get("radio") else (["-af", "lowpass=f=1000,aecho=0.8:0.5:35:0.35,volume=2.2"] if cast.get("muffle") else [])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".mp3", *af, "-ac", "1", "-ar", "44100", path], check=True)
    with wave.open(path) as w:
        dur = w.getnframes() / w.getframerate()
    if not words:
        ws = text.split()
        words = [{"w": x, "t": round(i * dur / len(ws), 3), "d": round(dur / len(ws), 3)} for i, x in enumerate(ws)]
    return dur, words


async def main():
    out = []
    for i, s in enumerate(story["segments"]):
        cast = story["cast"][s["who"]]
        p = f"{work}/audio/seg{i:02d}.wav"
        for attempt in range(6):
            try:
                dur, words = await speak(s["text"], cast, p)
                break
            except Exception as e:
                if attempt == 5:
                    raise
                print("voice retry", attempt + 1, type(e).__name__)
                await asyncio.sleep(5 * (attempt + 1))
        pause = s.get("pause", 0.55 if s["who"] == "N" else 0.4)
        out.append({"dur": round(dur, 3), "pause": pause, "words": words, "audio": p})
        print(i, s["who"], round(dur, 2), s["text"][:60])
    total = sum(x["dur"] + x["pause"] for x in out)
    json.dump({"fps": 24, "segments": out, "total": round(total, 2)}, open(f"{work}/timing.json", "w"), indent=1)
    print("total", round(total, 1), "s")

asyncio.run(main())
