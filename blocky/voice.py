"""Narration for every shot with edge-tts + word timings.
Writes out/voice.wav and out/timing.json:
 {"fps":30, "shots":[{"id","start","dur","words":[[t0,t1,word],...]}], "total":sec}
Usage: python blocky/voice.py
"""
import asyncio, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import importlib
story = importlib.import_module(os.environ.get("STORY", "story"))
import edge_tts

OUT = "out"
FPS = 24


VOICES = [story.VOICE, "en-US-AndrewNeural", "en-US-BrianNeural", "en-US-ChristopherNeural", "en-US-GuyNeural"]
PICK = {}


async def one_try(text, path, voice, rate=None, pitch=None):
    kw = dict(voice=voice, rate=rate or story.RATE, pitch=pitch or story.PITCH)
    try:
        com = edge_tts.Communicate(text, boundary="WordBoundary", **kw)
    except TypeError:
        com = edge_tts.Communicate(text, **kw)
    words = []
    with open(path, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                t0 = ch["offset"] / 1e7
                t1 = t0 + ch["duration"] / 1e7
                words.append([t0, t1, ch["text"]])
    return words


def one(text, path, shot=None):
    import time
    shot = shot or {}
    if shot.get("voice"):
        order = [shot["voice"], "en-US-JennyNeural", "en-US-AriaNeural"]
    else:
        order = [PICK["v"]] if "v" in PICK else VOICES
    for v in order:
        for attempt in range(3):
            try:
                w = asyncio.run(one_try(text, path, v, shot.get("rate"), shot.get("pitch")))
                if os.path.getsize(path) > 1000:
                    if not shot.get("voice"):
                        PICK["v"] = v
                    return w
            except Exception as e:
                print("voice fail", v, attempt, str(e)[:120])
                time.sleep(3 + 4 * attempt)
    raise SystemExit("no voice worked")


def dur(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(o.strip())


def main():
    os.makedirs(OUT, exist_ok=True)
    shots, t, parts = [], 0.0, []
    for i, s in enumerate(story.SHOTS):
        mp3 = f"{OUT}/v{i}.mp3"
        words = one(s["text"], mp3, s)
        wav = f"{OUT}/v{i}.wav"
        af = ["-af", "aecho=0.8:0.75:90|180:0.4|0.25,lowpass=f=3800,volume=0.9"] if s.get("fx") == "far" else []
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3] + af + ["-ac", "1", "-ar", "48000", wav], check=True)
        d = dur(wav)
        # shot length = voice + pad, rounded to whole frames
        sd = round((d + story.PAD) * FPS) / FPS
        pad = sd - d
        sil = f"{OUT}/s{i}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "anullsrc=r=48000:cl=mono", "-t", f"{pad:.3f}", sil], check=True)
        parts += [wav, sil]
        if not words:   # fallback: spread words evenly
            ws = s["text"].split()
            words = [[d * k / len(ws), d * (k + 1) / len(ws), w] for k, w in enumerate(ws)]
        shots.append({"id": s["id"], "start": round(t, 4), "dur": sd,
                      "words": [[round(t + a, 3), round(t + b, 3), w] for a, b, w in words]})
        t += sd
        print(s["id"], f"{d:.2f}s", len(words), "words")
    with open(f"{OUT}/list.txt", "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                    f"{OUT}/list.txt", f"{OUT}/voice.wav"], check=True)
    json.dump({"fps": FPS, "shots": shots, "total": round(t, 3)}, open(f"{OUT}/timing.json", "w"), indent=1)
    print("total", round(t, 2), "s", "voice", PICK.get("v"))


if __name__ == "__main__":
    main()
