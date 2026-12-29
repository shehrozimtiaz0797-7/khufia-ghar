"""Backup writer for Stick Happens (runs in khufia-ghar, which has GEMINI_API_KEY).
If the Claude writer task did not put 4 specs in stick-happens queue/<D> (D = tomorrow UTC), write the missing
slots with Gemini, validate them against the engine's vocabulary, and save them as <D>/<slot>.json for the
"stick-backup" branch. stick-happens daily.yml copies them in when its own queue/<D> is incomplete.
usage: python stick_writer.py D out_dir      Env: GEMINI_API_KEY"""
import json, os, random, re, sys, time, urllib.error, urllib.request

D, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
KEY = os.environ["GEMINI_API_KEY"]; API = "https://generativelanguage.googleapis.com/v1beta"
GH = "https://api.github.com/repos/shehrozimtiaz0797-7/stick-happens"
RAW = "https://raw.githubusercontent.com/shehrozimtiaz0797-7/stick-happens/main"

FACES = ["normal", "happy", "angry", "shock", "smug", "sad", "scared", "think"]
POSES = ["idle", "point", "shrug", "up", "hips", "facepalm", "think", "wave"]
SHOTS = ["wide", "medium", "close"]
MARKS = ["?", "!", "sweat", "anger", "sparkle"]
SFX = ["pop", "whoosh", "boom", "boing", "ding", "drum", "tick"]
SCENES = ["office", "home", "park", "plain", "classroom", "gym", "kitchen", "street", "cafe", "bedroom", "store", "jail"]
VOICES = ["en-US-GuyNeural", "en-US-ChristopherNeural", "en-US-EricNeural", "en-US-JennyNeural", "en-US-AriaNeural",
          "en-GB-OliverNeural", "en-GB-HollieNeural", "en-AU-NatashaNeural", "en-IN-PrabhatNeural"]
SHIRTS = ["#ff4d5e", "#3a86ff", "#1c7ed6", "#f08c00", "#2f9e44", "#ae3ec9", "#e64980", "#0ca678", "#f59f00", "#5c7cfa"]
TOPICS = ["morning alarm battles", "group chat chaos", "online class mute fails", "gym first day", "diet starting Monday",
          "phone battery at 1%", "autocorrect disasters", "cooking from a video", "pet that rules the house", "video game rage",
          "waiting for food delivery", "roommate habits", "job interview nerves", "self checkout machines", "losing the TV remote",
          "weekend plans vs reality", "smart home devices", "new year resolutions", "winter cold mornings", "AI chatbot homework",
          "parents and technology", "airport security lines", "trying to sleep early", "coffee addiction", "sibling rivalry"]


def get(url):
    # 29 Dec 2026: without a login GitHub allows only 60 calls an hour per machine address, shared with strangers ("403 rate limit exceeded")
    h = {"User-Agent": "stick-backup"}
    if url.startswith("https://api.github.com/") and os.environ.get("GH_TOKEN"): h["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read().decode()
        except urllib.error.HTTPError as e:
            if e.code == 404 or k == 3: raise
        except OSError:
            if k == 3: raise
        time.sleep(15 * (k + 1))


def have_slots():
    try:
        items = json.loads(get(f"{GH}/contents/queue/{D}?ref=main"))
    except urllib.error.HTTPError as e:
        if e.code == 404: return set(), []
        raise
    slots, ids = set(), []
    for it in items:
        if it["name"].endswith(".json"):
            s = json.loads(get(it["download_url"])); slots.add(int(s.get("slot", 0))); ids.append(s["id"])
    return slots, ids


def call(prompt):
    for m in ["gemini-flash-latest", "gemini-pro-latest", "gemini-flash-lite-latest", "gemini-2.5-flash"]:
        for t in range(3):
            try:
                body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}}
                req = urllib.request.Request(f"{API}/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"})
                return json.load(urllib.request.urlopen(req, timeout=150))["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                print(m, e.code, e.read().decode()[:200])
                if e.code in (404, 429): break  # not there, or no quota: next model
                time.sleep(15 * (t + 1))
            except Exception as e:
                print(m, e); time.sleep(10)
    raise SystemExit("gemini failed")


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40] or "skit"


def fix(sk, slot, scene, used_ids):
    """Force every field into the engine's vocabulary; returns a full spec."""
    lines = []
    for i, l in enumerate(sk["lines"][:12]):
        who = "a" if l.get("who") not in ("a", "b") else l["who"]
        say = " ".join(str(l.get("say", "")).split()[:9])
        if not say: continue
        if "*" not in say:
            w = say.split(); k = max(range(len(w)), key=lambda j: len(w[j].strip(".,!?…")))
            w[k] = "*" + w[k].rstrip(".,!?…") + "*" + w[k][len(w[k].rstrip(".,!?…")):]; say = " ".join(w)
        x = {"who": who, "say": say, "face": l.get("face") if l.get("face") in FACES else "normal",
             "pose": l.get("pose") if l.get("pose") in POSES else "idle",
             "shot": l.get("shot") if l.get("shot") in SHOTS else ["wide", "close", "medium"][i % 3], "pause": 0.2}
        if l.get("mark") in MARKS: x["mark"] = l["mark"]
        if l.get("sfx") in SFX: x["sfx"] = l["sfx"]
        r = l.get("react")
        if isinstance(r, str) and r in FACES: x["react"] = {("b" if who == "a" else "a"): {"face": r}}
        elif isinstance(r, dict):
            other = "b" if who == "a" else "a"; v = r.get(other) or next(iter(r.values()), None)
            if isinstance(v, str) and v in FACES: x["react"] = {other: {"face": v}}
            elif isinstance(v, dict) and v.get("face") in FACES:
                x["react"] = {other: {k2: v2 for k2, v2 in v.items() if (k2 == "face" and v2 in FACES) or (k2 == "pose" and v2 in POSES) or (k2 == "mark" and v2 in MARKS)}}
        lines.append(x)
    if len(lines) < 6: raise ValueError("too few lines")
    lines[0]["shot"] = "wide"; lines[-1].update({"shot": "close", "shake": True, "after_sfx": "drum"})
    title = re.sub(r"\s*#shorts\s*$", "", sk.get("title", "").strip())[:70] or "Stick Happens"
    sid = f"{D}-{slug(sk.get('slug') or title)}"
    while sid in used_ids: sid += "-b"
    used_ids.append(sid)
    v1, v2 = random.sample(VOICES, 2); c1, c2 = random.sample(SHIRTS, 2)
    tags = [t for t in sk.get("tags", []) if isinstance(t, str)][:10] + ["stickman", "stickman comedy", "funny", "shorts", "comedy"]
    hashtags = " ".join("#" + re.sub(r"[^A-Za-z0-9]", "", t) for t in ["shorts", "stickman", "comedy"] + tags[:2])
    return {"id": sid, "slot": slot, "topic": sk.get("topic", ""), "title": title + " #shorts",
            "description": f"{title} #shorts\n\nOriginal stickman comedy. New skits every day on Stick Happens. Subscribe so you don't miss tomorrow's one!\n\n{hashtags}",
            "tags": list(dict.fromkeys(tags))[:15],
            "skit": {"scene": scene, "end_shot": "wide", "tail": 1.4, "lead": 0.3,
                     "cast": {"a": {"outfit": "casual", "shirt": c1, "pants": "#2b2b3a", "x": 330, "voice": {"free": v1, "rate": "-2%", "pitch": "+0Hz"}},
                              "b": {"outfit": "casual", "shirt": c2, "pants": "#3b3b4f", "x": 750, "voice": {"free": v2, "rate": "-2%", "pitch": "+0Hz"}}},
                     "lines": lines}}


have, ids = have_slots()
missing = [s for s in range(4) if s not in have]
print("queue", D, "has slots", sorted(have), "missing", missing)
if not missing:
    sys.exit(0)
try:
    hist = json.loads(get(f"{RAW}/history.json"))
except Exception:
    hist = []
recent = [h.get("title", "") for h in hist[-40:]]
scenes = random.sample(SCENES[:-1], len(missing)); topics = random.sample(TOPICS, len(missing))
try:  # today's trend topics from the backup brain (empire-maps-pipeline, branch "brain")
    tr = json.loads(get("https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/brain/brain/trends.json"))
    pool = [t for t in tr.get("comedy_topics", []) if isinstance(t, str)]
    if len(pool) >= len(missing): topics = random.sample(pool, len(missing)); print("using trend topics:", topics)
except Exception as e:
    print("no brain trends:", e)
example = {"title": "I Begged My Friend For Zero Spoilers… 🍿😂", "slug": "no-spoilers", "topic": "movie spoilers",
           "tags": ["movie spoilers", "friends", "relatable"],
           "lines": [{"who": "a", "say": "I saw the *big* movie last night!", "face": "happy", "pose": "wave", "shot": "wide", "sfx": "pop", "react": {"b": {"face": "shock"}}},
                     {"who": "b", "say": "Stop! Don't *spoil* anything!", "face": "shock", "pose": "up", "shot": "close", "mark": "!"}]}
prompt = f"""You write original, kind, family-friendly stickman comedy skits for the YouTube Shorts channel "Stick Happens".
Write {len(missing)} DIFFERENT skits, one per (topic, place): {json.dumps(list(zip(topics, scenes)))}.
Each skit: 2 characters "a" and "b", 10-12 lines, each line at most 8 words, simple English.
Line 1 is a hook with conflict. Build up. The LAST line is a surprising flip punchline.
Put ONE *keyword* in stars in every line. Vary faces/poses/shots and add reactions.
faces: {FACES}; poses: {POSES}; shots: {SHOTS}; marks: {MARKS}; sfx: {SFX}.
Never: real people, celebrities, brands, logos, copyrighted characters, politics, religion, tragedies, insults to groups, sexual content, shopping/gift-card jokes.
Do not reuse these recent titles: {json.dumps(recent)}
Title: catchy, true to the skit, under 60 chars, 1-2 emojis at the end, no hashtags.
Format example (shortened): {json.dumps(example, ensure_ascii=False)}
Return JSON: {{"skits": [{{"title": "...", "slug": "short-kebab-id", "topic": "...", "tags": ["5-10 tags"], "lines": [...]}}]}}"""
def skits_of(text):
    """The skits, however Gemini wraps them: {"skits": [...]}, [{"skits": [...]}] or a bare [...]."""
    d = json.loads(re.sub(r"^```(json)?|```$", "", text.strip()))
    if isinstance(d, list) and d and isinstance(d[0], dict) and "skits" in d[0]: d = d[0]
    if isinstance(d, dict): d = d.get("skits", [])
    return [s for s in d if isinstance(s, dict) and s.get("lines")] if isinstance(d, list) else []


skits = []
for k in range(3):
    try:
        skits = skits_of(call(prompt))
    except ValueError as e:
        print("bad answer:", e)
    if skits: break
if not skits: raise SystemExit("no usable skits from Gemini")
n = 0
for slot, scene, sk in zip(missing, scenes, skits):
    try:
        spec = fix(sk, slot, scene, ids)
    except Exception as e:
        print("skip bad skit:", e); continue
    json.dump(spec, open(f"{OUT}/{slot + 1}.json", "w"), indent=1, ensure_ascii=False)
    print("wrote", spec["id"], "|", spec["title"], "|", scene, "|", len(spec["skit"]["lines"]), "lines"); n += 1
print("backup specs:", n)
