"""Days Left: Gemini writes one original survival story as story.json for sim.py, then it is checked and repaired.
Usage: python gen.py out.json history.json [topic]   (env GEMINI_API_KEY)"""
import json, os, sys, re, random, time, urllib.request, urllib.error

KEY = os.environ["GEMINI_API_KEY"]
API = "https://generativelanguage.googleapis.com/v1beta"
out = sys.argv[1]
hist_path = sys.argv[2]
forced = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else None
history = json.load(open(hist_path)) if os.path.exists(hist_path) else []

PROPS = {
    "insulation": "yellow insulation in walls and roof, triple glass windows",
    "stove": "wood stove in the basement with chimney",
    "wood": "huge firewood stack in the basement",
    "pipe_broken": "old city water pipe outside, cracked (bad thing)",
    "well": "private water well drilled under the house with pump",
    "food": "shelves of canned food in the basement",
    "garden": "indoor garden with purple grow lights upstairs",
    "battery": "wall of batteries in the basement",
    "turbine_pole": "wind turbine on the roof",
    "fun": "projector screen and bookshelf (entertainment)",
    "boards": "wooden planks nailed over windows and door",
    "sandbags": "sandbag walls around the house",
    "fence": "tall steel spiked fence around the yard",
    "tanks": "big blue water storage tanks in the basement",
    "generator": "yellow diesel generator in the basement",
    "solar": "solar panels on the roof",
    "antenna": "radio antenna on the roof and a radio inside",
    "cameras": "security cameras on the walls",
    "first_aid": "first-aid / medical cabinet in the basement",
    "safe_door": "steel vault door to a safe room in the basement",
    "ac": "air-conditioning units on the walls",
}
SLOTS = [["stove", "first_aid"], ["wood", "tanks", "generator"], ["battery", "safe_door"], ["turbine_pole"], ["garden"], ["fun"]]
EFFECTS = {"snow": "0..1 snow amount", "night": "0..1 darkness", "heat": "0..1 orange heatwave sky", "flood": "0..1 flood water level outside",
           "rain": "0 or 1 rain", "lightning": "true/false storm flashes", "zombies": "number 0..8 of zombies in the yard", "ufo": "true/false alien ship above",
           "fire": "0..1 flames burning in the yard", "swarm": "0..1 cloud of insects/bats/drones in the sky", "ash": "0..1 grey ash/smoke/fog sky with falling ash"}
CAMS = ["wide", "house", "living", "basement", "roof", "well", "pipe", "garden", "door"]
COLORS = {"red": [255, 80, 80], "yellow": [245, 196, 40], "blue": [110, 180, 255], "green": [120, 220, 120], "orange": [240, 140, 40],
          "purple": [200, 140, 255], "cyan": [120, 220, 240]}

SEEDS = ["a 100-year winter", "a zombie outbreak in your town", "a flood that will cover the whole city", "a heatwave of 60 degrees",
         "an alien ship arriving over your house", "a total power blackout for one year", "a hurricane heading straight at you",
         "the internet shutting down forever", "a volcano ash cloud blocking the sun", "a giant solar storm", "a 5-year drought with no rain",
         "a deadly virus and a city lockdown", "a meteor that will hit 100 km away", "a robot uprising", "monsters that only come out at night",
         "living alone in the house for 365 days for $1,000,000", "your house becoming the last safe place on Earth",
         "a nuclear winter warning", "a wildfire surrounding your neighbourhood", "the sun not rising for 6 months",
         "a swarm of locusts eating every crop", "the ocean rising 30 metres", "gravity getting weaker every day",
         "a mysterious fog that makes people disappear", "an earthquake swarm under your city",
         "a giant spider invasion", "a tsunami warning for your coast", "a sandstorm that lasts a month", "an ice age starting overnight",
         "every phone and car stopping at once", "a mega tornado season", "a black hole passing near the solar system",
         "your neighbours turning into vampires", "a war between AI computers", "a 2-year city quarantine", "a giant sea monster on the coast",
         "the moon getting closer to Earth", "acid rain for 90 days", "an asteroid mining accident falling on your town",
         "a sleeping sickness where nobody can stay awake", "time freezing for everyone except your family",
         "a dinosaur zoo breakout next to your house", "the air outside becoming toxic", "a never-ending thunderstorm",
         "a stock market crash and no money in banks"]
import datetime
slot = int(os.environ.get("SLOT", "0"))
day = datetime.date.today().toordinal()
recent = [h.get("topic", "") for h in history[-40:]]
order = [SEEDS[(day * 3 + i) % len(SEEDS)] for i in range(len(SEEDS))]
fresh = [x for x in order if x not in recent] or order
topic = forced or fresh[slot % len(fresh)]  # each slot takes a different fresh topic
prev_titles = [h.get("title", "") for h in history[-40:]]

PROMPT = f"""You write scripts for "Days Left", an English YouTube Shorts channel of animated survival stories (flat 2D cartoon).
Format (original, do not copy any existing channel): narrator speaks to the viewer as "you". A disaster is coming in N days, you have a budget,
a family of four in a normal house (cut-away view: upstairs room, living room, basement, yard, roof, water well underground).
You go step by step, buy and build things (budget goes down, days go down), then a final twist and a question for the comments.

Topic for this episode: {topic}
Do not reuse these earlier titles or twists: {json.dumps(prev_titles)}

Rules:
- 14 to 16 segments. Each segment is ONE short spoken sentence (max 16 words), simple punchy English, numbers written as digits.
- The whole script must be 150 to 190 words (about 60-70 seconds when spoken). Never mention prices in the text; the budget counter shows them.
- Segment 1 is the hook: the disaster + how many days. Segment 1 MUST set the effect that shows the danger (a little of it), and the "Day zero" segment sets it to the maximum, so viewers SEE the disaster. Segment 2 gives the budget and the family. Segment 3 is exactly "Here's the plan."
- 4 or 5 steps, each step label is ONE word of max 9 letters (like HEAT, WATER, SHIELD). Each step starts with a segment "Step one: <label>." that explains the danger, then 1-2 segments of what you buy/build.
- Near the end: a time-jump segment ("Day zero..."), then a creepy/funny twist segment shown with a clock overlay, then the last segment is a yes/no question.
- Only use these props (set them true when bought): {json.dumps(PROPS)}
- Only use these effects: {json.dumps(EFFECTS)}
- Cameras (where we look): {CAMS}
- Every purchase segment has a "spend" event; total spend must be less than the budget but leave under 5% at the end. Days only go down.
- The family must be visible: set "family": true in segment 2.
Return JSON only, exactly this shape:
{{"title": "YouTube title, under 70 chars, starts with 'You Have' or 'What If'",
 "description": "2 short lines for YouTube description",
 "tags": ["10 to 15 search tags"],
 "days": 40, "budget": 150000, "days_label": "UNTIL <EVENT> (max 14 chars)", "steps": ["HEAT", "WATER", "..."],
 "keywords": {{"word": "red|yellow|blue|green|orange|purple|cyan"}},
 "segments": [
  {{"text": "...", "cam": "wide", "events": [{{"type": "set", "values": {{"zombies": 4}}}}]}},
  {{"text": "...", "cam": "house", "events": [{{"type": "step", "n": 0}}]}},
  {{"text": "...", "cam": "basement", "events": [{{"type": "set", "values": {{"generator": true}}}}, {{"type": "spend", "amount": 12000}}, {{"type": "days", "value": 33}}]}},
  {{"text": "...", "cam": "door", "overlay": {{"type": "clock", "text": "3:00", "sub": "DAY 21"}}, "events": []}},
  {{"text": "Do you open it?", "cam": "wide", "overlay": {{"type": "choice", "options": ["OPEN IT", "IGNORE IT"], "next": "NEXT: <short teaser>"}}}}
 ]}}"""


def models():
    req = urllib.request.Request(f"{API}/models?key={KEY}&pageSize=200")
    return [m["name"].split("/")[-1] for m in json.load(urllib.request.urlopen(req))["models"]]


def ver(m):
    v = re.findall(r"(\d+(?:\.\d+)?)", m)
    return float(v[0]) if v else 0.0


try:
    ALL = models()
except Exception as e:
    print("cannot list Gemini models:", e); ALL = []
TEXTS = ["gemini-flash-latest"] + sorted([m for m in ALL if "flash" in m and not any(x in m for x in ("tts", "image", "live", "audio", "embed"))],
                                          key=lambda m: (-ver(m), "lite" in m, "preview" in m))
TEXTS = [m for m in TEXTS if m in ALL]


def ask(prompt):
    last = None
    for m in TEXTS:
        for attempt in range(2):
            try:
                body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}}
                req = urllib.request.Request(f"{API}/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"})
                r = json.load(urllib.request.urlopen(req, timeout=180))
                return json.loads(r["candidates"][0]["content"]["parts"][0]["text"]), m
            except urllib.error.HTTPError as e:
                last = e; print("gemini", m, e.code, e.read().decode()[:200])
                if e.code in (500, 503):
                    time.sleep(15); continue
                break
            except (json.JSONDecodeError, KeyError) as e:
                last = e; print("bad json from", m, e)
                continue
    raise SystemExit(f"no model worked: {last}")


def fix(st):
    st["days"] = int(st.get("days") or 30); st["budget"] = int(st.get("budget") or 100000)
    st["steps"] = [str(x).upper().split()[0].strip(",.&:")[:10] if str(x).strip() else "PLAN" for x in st.get("steps", [])][:5] or ["PLAN"]
    st["days_label"] = str(st.get("days_label", "DAYS LEFT")).upper()[:14]
    st["list_title"] = "THE PLAN"
    st["keywords"] = {k.lower(): COLORS.get(str(v).lower(), COLORS["yellow"]) for k, v in (st.get("keywords") or {}).items()}
    segs = st["segments"]
    used_slot = {}
    days = st["days"]; spent = 0
    for s in segs:
        s["text"] = str(s.get("text", "")).strip()
        if s.get("cam") not in CAMS:
            s["cam"] = "house"
        evs = []
        for ev in s.get("events", []) or []:
            ty = ev.get("type")
            if ty == "set":
                vals = {}
                for k, v in (ev.get("values") or {}).items():
                    if k in PROPS:
                        slot = next((i for i, sl in enumerate(SLOTS) if k in sl), None)
                        if slot is not None and used_slot.get(slot, k) != k:
                            continue  # one prop per physical spot
                        if slot is not None:
                            used_slot[slot] = k
                        vals[k] = bool(v)
                    elif k in ("snow", "night", "heat", "flood", "rain", "fire", "swarm", "ash"):
                        vals[k] = max(0.0, min(1.0, float(v)))
                    elif k == "zombies":
                        vals[k] = max(0, min(8, int(v)))
                    elif k in ("ufo", "lightning", "family", "show_list"):
                        vals[k] = bool(v)
                if vals:
                    evs.append({"type": "set", "values": vals})
            elif ty == "spend":
                amt = abs(int(ev.get("amount", 0)))
                if amt > 0:
                    evs.append({"type": "spend", "amount": amt}); spent += amt
            elif ty == "days":
                v = int(ev.get("value", days))
                if v <= days:
                    evs.append({"type": "days", "value": v}); days = v
            elif ty == "step":
                n = int(ev.get("n", 0))
                if 0 <= n < len(st["steps"]):
                    evs.append({"type": "step", "n": n})
        s["events"] = evs
        ov = s.get("overlay")
        if ov and ov.get("type") == "choice":
            opts = ov.get("options") or ["YES", "NO"]
            ov["options"] = [[str(opts[0]).upper()[:14], [60, 170, 90]], [str(opts[1] if len(opts) > 1 else "NO").upper()[:14], [210, 50, 50]]]
            ov["next"] = str(ov.get("next", "")).upper()[:34]
            s["pause"] = 1.5
        elif ov and ov.get("type") == "clock":
            ov["text"] = str(ov.get("text", "3:00"))[:5]; ov["sub"] = str(ov.get("sub", "")).upper()[:12]
        elif ov:
            s.pop("overlay")
    # money must fit the budget
    if spent > st["budget"]:
        k = st["budget"] * 0.97 / spent
        for s in segs:
            for ev in s["events"]:
                if ev["type"] == "spend":
                    ev["amount"] = int(ev["amount"] * k / 500) * 500
    # family visible + plan list shown
    segs[min(1, len(segs) - 1)]["events"].insert(0, {"type": "set", "values": {"family": True}})
    segs[min(2, len(segs) - 1)]["events"].insert(0, {"type": "set", "values": {"show_list": True}})
    # make sure the disaster is visible: segment 1 shows a little of it, "Day zero" shows it fully
    eff_keys = ("snow", "night", "heat", "flood", "rain", "fire", "swarm", "ash", "zombies", "ufo", "lightning")
    has = lambda sg: any(e["type"] == "set" and any(k in e["values"] for k in eff_keys) for e in sg["events"])
    tl = (st.get("topic", "") + " " + st.get("title", "")).lower()
    rules = [(("fog", "ash", "smoke", "volcano", "toxic", "dust", "sand"), {"ash": 0.5}), (("fire", "wildfire", "heat", "sun "), {"fire": 0.4, "heat": 0.5}),
             (("flood", "ocean", "tsunami", "sea ", "hurricane", "rain"), {"flood": 0.2, "rain": 1.0}), (("zombie", "vampire", "monster"), {"zombies": 3, "night": 0.4}),
             (("alien", "ufo", "space"), {"ufo": True}), (("locust", "insect", "spider", "swarm", "bat", "drone", "robot"), {"swarm": 0.4}),
             (("winter", "ice", "snow", "cold", "freez"), {"snow": 0.3}), (("dark", "night", "blackout", "never rose", "sun not"), {"night": 0.6}),
             (("storm", "tornado", "thunder", "lightning"), {"rain": 1.0, "lightning": True})]
    eff = next((v for keys, v in rules if any(k in tl for k in keys)), {"night": 0.3})
    if segs and not has(segs[0]):
        segs[0]["events"].insert(0, {"type": "set", "values": dict(eff)})
    for sg in segs:
        if sg["text"].lower().startswith("day zero") and not has(sg):
            full = {k: (1.0 if isinstance(v, float) else (6 if k == "zombies" else v)) for k, v in eff.items()}
            sg["events"].insert(0, {"type": "set", "values": full})
    if len(segs) >= 3 and not any((s.get("overlay") or {}).get("type") == "clock" for s in segs):
        m = re.search(r"(\d{1,2}:\d{2})", segs[-2]["text"])
        segs[-2]["overlay"] = {"type": "clock", "text": m.group(1) if m else "3:00", "sub": ""}
    if not any((s.get("overlay") or {}).get("type") == "choice" for s in segs):
        segs[-1]["overlay"] = {"type": "choice", "options": [["YES", [60, 170, 90]], ["NO", [210, 50, 50]]], "next": ""}
        segs[-1]["pause"] = 1.5
    return st


def check(st):
    n = len(st["segments"])
    words = sum(len(s["text"].split()) for s in st["segments"])
    steps = sum(1 for s in st["segments"] for e in s["events"] if e["type"] == "step")
    props = {k for s in st["segments"] for e in s["events"] if e["type"] == "set" for k in e["values"] if k in PROPS}
    ok = 12 <= n <= 19 and 120 <= words <= 215 and steps >= 3 and len(props) >= 4
    return ok, dict(segments=n, words=words, steps=steps, props=sorted(props))


def from_queue():
    """Stories written ahead of time (sim/queue/*.json), used when Gemini is not available."""
    import glob
    used = {h.get("topic") for h in history}
    fresh = [p for p in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "queue", "*.json")))
             if json.load(open(p)).get("topic") not in used]
    if not fresh:
        raise SystemExit("Gemini unavailable and the story queue is empty")
    p = fresh[slot % len(fresh)]
    print("using queued story", p)
    return json.load(open(p)), "queue"


for attempt in range(3):
    try:
        raw, model = ask(PROMPT)
    except SystemExit as e:
        print("Gemini failed:", e)
        raw, model = from_queue()
        topic = raw.get("topic", topic)
    raw["topic"] = topic
    try:
        st = fix(raw)
        ok, info = check(st)
    except Exception as e:
        ok, info = False, {"error": str(e)}
    print("attempt", attempt, model, ok, info)
    if ok:
        break
if not ok:
    raise SystemExit("story failed checks")
st["topic"] = topic
st["model"] = model
json.dump(st, open(out, "w"), indent=1, ensure_ascii=False)
print("TITLE:", st["title"])
for s in st["segments"]:
    print(" -", s["cam"], "|", s["text"])
