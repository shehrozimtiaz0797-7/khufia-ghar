"""Khufia Ghar: writes one episode with Gemini (Urdu), makes the voice with Gemini TTS,
and saves work/shots.json + work/audio/*.wav + work/meta.json.
Env: GEMINI_API_KEY. Optional: TOPIC (idea override), EPISODE (number)."""
import os, json, base64, wave, time, random, re, urllib.request, urllib.error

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
            if e.code in (429, 500, 503) and t < tries - 1:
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
def pick(prefs, need):
    for p in prefs:
        if p in ALL:
            return p
    c = [m for m in ALL if need(m)]
    return sorted(c)[-1] if c else prefs[0]

TEXT = pick(["gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash"], lambda m: "flash" in m and "tts" not in m and "image" not in m and "live" not in m)
TTS = pick(["gemini-2.5-flash-preview-tts", "gemini-2.5-flash-tts"], lambda m: "tts" in m)
print("models:", TEXT, TTS)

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
- 9 to 13 shots. First shot must hook in under 2 seconds (a question or shocking line). Last shot: a twist or punchline, then the narrator asks viewers to comment what happens next.
- Every shot has exactly one spoken line in natural spoken Urdu (Urdu script, simple words, max 14 words). speaker is N (narrator), A or B.
- act must be one of {ACTS}; to (only for walk/run) one of {SPOTS}; cam one of {CAMS}; light one of {LIGHTS}; who is A or B (the one acting).
- Vary cameras; use close for reactions, wide to set the scene, low/top for suspense.
Return JSON only:
{{"title_ur": "...", "title_en": "short English hook title under 60 chars", "description_ur": "2 lines", "tags": ["..."],
 "shots": [{{"speaker": "N", "line": "...", "who": "A", "act": "walk", "to": "painting", "cam": "wide", "light": "normal"}}]}}"""

r = call(TEXT, {"contents": [{"parts": [{"text": PROMPT}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}})
txt = r["candidates"][0]["content"]["parts"][0]["text"]
ep = json.loads(txt)
shots = ep["shots"]
print(json.dumps(ep, ensure_ascii=False, indent=1)[:3000])

VOICE = {"N": "Charon", "A": "Puck", "B": "Fenrir"}
STYLE = {"N": "Say in Urdu, slow, mysterious storyteller voice:",
         "A": "Say in Urdu, curious young voice:",
         "B": "Say in Urdu, funny nervous uncle voice:"}


def tts(text, spk, path):
    body = {"contents": [{"parts": [{"text": f"{STYLE.get(spk, STYLE['N'])} {text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE.get(spk, "Charon")}}}}}
    r = call(TTS, body)
    part = r["candidates"][0]["content"]["parts"][0]["inlineData"]
    pcm = base64.b64decode(part["data"])
    rate = int(re.search(r"rate=(\d+)", part.get("mimeType", "rate=24000")).group(1))
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return len(pcm) / 2 / rate


fixed = []
for i, s in enumerate(shots):
    s = {k: s.get(k) for k in ("speaker", "line", "who", "act", "to", "cam", "light")}
    s["who"] = s["who"] if s["who"] in ("A", "B") else "A"
    s["act"] = s["act"] if s["act"] in ACTS else "idle"
    s["cam"] = s["cam"] if s["cam"] in CAMS else "medium"
    s["light"] = s["light"] if s["light"] in LIGHTS else "normal"
    if s["act"] in ("walk", "run") and s.get("to") not in SPOTS:
        s["act"] = "look"
    path = f"{OUT}/audio/{i:02d}.wav"
    d = tts(s["line"], s.get("speaker", "N"), path)
    s["audio"] = path
    s["dur"] = round(max(d + 0.35, 1.8), 2)
    print(i, s["speaker"], round(d, 2), s["line"])
    fixed.append(s)
    time.sleep(1)

json.dump({"fps": 24, "shots": fixed}, open(f"{OUT}/shots.json", "w"), ensure_ascii=False, indent=1)
meta = {k: ep.get(k) for k in ("title_ur", "title_en", "description_ur", "tags")}
meta["topic"] = topic
json.dump(meta, open(f"{OUT}/meta.json", "w"), ensure_ascii=False, indent=1)
print("total sec", round(sum(s["dur"] for s in fixed), 1))
