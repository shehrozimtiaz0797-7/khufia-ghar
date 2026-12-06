"""Khufia Ghar: writes one episode with Gemini (Urdu), makes the voice with Gemini TTS,
and saves work/shots.json + work/audio/*.wav + work/meta.json.
Env: GEMINI_API_KEY. Optional: TOPIC (idea override), EPISODE (number)."""
import os, json, base64, wave, time, random, re, subprocess, urllib.request, urllib.error

KEY = os.environ["GEMINI_API_KEY"]
API = "https://generativelanguage.googleapis.com/v1beta"
OUT = "work"
os.makedirs(f"{OUT}/audio", exist_ok=True)


def call(model, body, tries=4):
    url = f"{API}/models/{model}:generateContent?key={KEY}"
    for t in range(tries):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=180))
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            print("gemini", model, e.code, msg)
            if e.code in (500, 503) and t < tries - 1:
                time.sleep(20 * (t + 1)); continue
            raise
        except Exception as e:
            print("gemini err", e)
            if t < tries - 1:
                time.sleep(10); continue
            raise


def models():
    req = urllib.request.Request(f"{API}/models?key={KEY}&pageSize=200")
    return [m["name"].split("/")[-1] for m in json.load(urllib.request.urlopen(req))["models"]]


ALL = models()
print("available:", ALL)


def ver(m):
    v = re.findall(r"(\d+(?:\.\d+)?)", m)
    return float(v[0]) if v else 0.0


def ranked(prefs, need):
    c = sorted([m for m in ALL if need(m)], key=lambda m: (-ver(m), "lite" in m, "preview" in m, m))
    return [p for p in prefs if p in ALL] + [m for m in c if m not in prefs]


TEXTS = ranked(["gemini-flash-latest"], lambda m: "flash" in m and not any(x in m for x in ("tts", "image", "live", "audio", "embed", "thinking")))
TTSS = ranked([], lambda m: "tts" in m)
print("text models:", TEXTS[:5], "tts models:", TTSS[:5])


def call_any(names, body):
    last = None
    for m in names:
        try:
            r = call(m, body)
            if names[0] != m:
                names.remove(m); names.insert(0, m)
            return r
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 403, 404, 429):
                continue
            raise
    raise last

ACTS = ["walk", "run", "look", "scared", "laugh", "fall", "point", "push_painting", "open_door", "search_wall", "idle"]
SPOTS = ["center", "door", "painting", "stairs", "window", "sofa", "table", "tunnel"]
CAMS = ["wide", "medium", "close", "low", "top", "over"]
LIGHTS = ["normal", "dark", "flicker"]

IDEAS = [
    "purani tasveer ke peeche khufia raasta", "raat ko darwaza khud khulta hai", "seedhiyon ke neeche se awaaz",
    "khidki par saya", "deewar mein chhupa khazana ka naqsha", "Chacha Bhola ka mazaq jo ulta par gaya",
    "bijli jaati hai aur tasveer ki aankhen hilti hain", "Guddu akela ghar mein, koi peeche hai",
]
topic = os.environ.get("TOPIC") or random.choice(IDEAS)

PROMPT = f"""You write a 45-60 second vertical YouTube Short for the Urdu channel "Khufia Ghar".
Style: 3D animated mini story that mixes mystery (secret passages), light horror suspense and comedy, family friendly, no gore, no real people, no brands.
Fixed cast (original characters, simple mannequin dummies):
- A = "Guddu": curious, brave-ish, blue suit.
- B = "Chacha Bhola": funny uncle in red suit with a hat, scared easily, cracks jokes.
One set only: a living room with a sofa, a table, stairs, a window, a blue front door, and an old painting of a bearded old man on the back wall that can swing open to reveal a dark stone tunnel.
Idea for this episode: {topic}.
Rules:
- 8 to 11 shots, total spoken time 40-55 seconds. First shot must hook in under 2 seconds (a question or shocking line). Last shot: a twist or punchline, then the narrator asks viewers to comment what happens next.
- Every shot has exactly one spoken line in natural spoken Urdu (Urdu script, simple words, max 10 words). speaker is N (narrator), A or B.
- act must be one of {ACTS}; to (only for walk/run) one of {SPOTS}; cam one of {CAMS}; light one of {LIGHTS}; who is A or B (the one acting).
- Vary cameras; use close for reactions, wide to set the scene, low/top for suspense.
Return JSON only:
{{"title_ur": "...", "title_en": "short English hook title under 60 chars", "description_ur": "2 lines", "tags": ["..."],
 "shots": [{{"speaker": "N", "line": "...", "who": "A", "act": "walk", "to": "painting", "cam": "wide", "light": "normal"}}]}}"""

r = call_any(TEXTS, {"contents": [{"parts": [{"text": PROMPT}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}})
txt = r["candidates"][0]["content"]["parts"][0]["text"]
ep = json.loads(txt)
shots = ep["shots"]
print(json.dumps(ep, ensure_ascii=False, indent=1)[:3000])

VOICE = {"N": "Charon", "A": "Puck", "B": "Fenrir"}
STYLE = {"N": "Say in Urdu, mysterious storyteller voice, natural brisk pace:",
         "A": "Say in Urdu, curious excited young voice, quick:",
         "B": "Say in Urdu, funny nervous uncle voice, quick:"}


EDGE = {"N": ("ur-PK-AsadNeural", "+0Hz", "+0%"), "A": ("ur-PK-UzmaNeural", "+12Hz", "+8%"), "B": ("ur-IN-SalmanNeural", "-6Hz", "+5%")}
USE_EDGE = False


def edge_tts(text, spk, path):
    v, pitch, rate = EDGE.get(spk, EDGE["N"])
    subprocess.run(["python3", "-m", "edge_tts", "--voice", v, f"--pitch={pitch}", f"--rate={rate}", "--text", text, "--write-media", path + ".mp3"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".mp3", "-ac", "1", "-ar", "24000", path], check=True)
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def tts(text, spk, path):
    global USE_EDGE
    if not USE_EDGE:
        try:
            return gemini_tts(text, spk, path)
        except Exception as e:
            print("Gemini TTS unavailable, switching to Edge voices:", str(e)[:120])
            USE_EDGE = True
    return edge_tts(text, spk, path)


def gemini_tts(text, spk, path):
    body = {"contents": [{"parts": [{"text": f"{STYLE.get(spk, STYLE['N'])} {text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE.get(spk, "Charon")}}}}}
    r = call_any(TTSS, body)
    part = r["candidates"][0]["content"]["parts"][0]["inlineData"]
    print("  audio", part.get("mimeType"), len(part["data"]))
    raw = base64.b64decode(part["data"])
    mime = part.get("mimeType", "")
    if raw[:4] == b"RIFF":  # already a WAV file
        open(path, "wb").write(raw)
        with wave.open(path) as w:
            return w.getnframes() / w.getframerate()
    if raw[:3] == b"ID3" or raw[:2] in (b"\xff\xfb", b"\xff\xf3") or "mp3" in mime or "mpeg" in mime:
        open(path + ".mp3", "wb").write(raw)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".mp3", "-ac", "1", "-ar", "24000", path], check=True)
        with wave.open(path) as w:
            return w.getnframes() / w.getframerate()
    m = re.search(r"rate=(\d+)", mime)
    rate = int(m.group(1)) if m else 24000
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(raw)
    return len(raw) / 2 / rate


def voice_all():
    out = []
    for i, s in enumerate(shots):
        s = {k: s.get(k) for k in ("speaker", "line", "who", "act", "to", "cam", "light")}
        s["who"] = s["who"] if s["who"] in ("A", "B") else "A"
        s["act"] = s["act"] if s["act"] in ACTS else "idle"
        s["cam"] = s["cam"] if s["cam"] in CAMS else "medium"
        s["light"] = s["light"] if s["light"] in LIGHTS else "normal"
        if s["act"] in ("walk", "run") and s.get("to") not in SPOTS:
            s["act"] = "look"
        path = f"{OUT}/audio/{i:02d}.wav"
        was_edge = USE_EDGE
        tts(s["line"], s.get("speaker", "N"), path + ".raw.wav")
        if USE_EDGE and not was_edge and i > 0:
            return None  # switched voice engine mid-way: redo every line with one engine
        # trim silence at both ends and speed up a little (pitch kept)
        speed = "1.0" if USE_EDGE else "1.12"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".raw.wav", "-af",
                        f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo={speed}",
                        "-ac", "1", "-ar", "24000", path], check=True)
        with wave.open(path) as w:
            d = w.getnframes() / w.getframerate()
        s["audio"] = path
        s["dur"] = round(max(d + 0.3, 1.6), 2)
        print(i, s["speaker"], round(d, 2), s["line"])
        out.append(s)
        time.sleep(1)
    return out


fixed = voice_all() or voice_all()
print("voice engine:", "edge" if USE_EDGE else "gemini")

json.dump({"fps": 24, "shots": fixed}, open(f"{OUT}/shots.json", "w"), ensure_ascii=False, indent=1)
meta = {k: ep.get(k) for k in ("title_ur", "title_en", "description_ur", "tags")}
meta["topic"] = topic
json.dump(meta, open(f"{OUT}/meta.json", "w"), ensure_ascii=False, indent=1)
print("total sec", round(sum(s["dur"] for s in fixed), 1))
