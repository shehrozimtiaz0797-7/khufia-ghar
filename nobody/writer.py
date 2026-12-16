"""Nobody Leaves: write the next N parts of the running POV horror series with Gemini.
Reads nobody/series.json (bible + summaries of every part so far), writes work/p1.json .. work/pN.json
(same format as stories/s00_pov_test.json) and an updated work/series.json.
Env: GEMINI_API_KEY.  usage: python nobody/writer.py 3"""
import json, os, re, sys, time, urllib.request, urllib.error

N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
KEY = os.environ["GEMINI_API_KEY"]
API = "https://generativelanguage.googleapis.com/v1beta"
os.makedirs("work", exist_ok=True)
series = json.load(open("nobody/series.json"))
example = json.load(open("nobody/stories/s00_pov_test.json"))

CAMS = {
    "pov_desk": "you, seated at your desk, looking at the front of the classroom (board, clock)",
    "pov_phone": "looking down at your phone in your hands (use with a 'phone' chat)",
    "pov_door": "from your desk, looking at the classroom door with its little window",
    "door_window": "standing closer, looking at the door and its little window",
    "door_window_close": "face right at the little door window (scariest shot)",
    "class_wide": "wide shot of the empty classroom from the back corner",
    "class_wide2": "wide shot of the classroom from the other back corner",
    "clock": "close-up of the wall clock",
    "hall_long": "looking down the long dark hallway with lockers and an EXIT door at the end",
    "window": "the classroom windows on the left wall",
    "hall_empty_door": "close on the door handle from inside (use with acts {\"DOOR\": \"handle\"} when the handle turns)",
}
LIGHTS = ["day", "evening", "flicker", "dark"]
SFX = ["clock", "buzz", "ding", "knock", "door_close", "bell", "rattle", "pa", "power_down", "drone", "handle", "hit"]


def call(body, tries=4):
    models = ["gemini-flash-latest", "gemini-pro-latest", "gemini-flash-lite-latest", "gemini-2.5-flash"]
    last = None
    for m in models:
        for t in range(tries):
            try:
                req = urllib.request.Request(f"{API}/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(),
                                             {"Content-Type": "application/json"})
                r = json.load(urllib.request.urlopen(req, timeout=240))
                return r["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                last = f"{m} {e.code} {e.read().decode()[:200]}"; print(last)
                if e.code == 404:
                    break
                time.sleep(15 * (t + 1))
            except Exception as e:
                last = f"{m} {e}"; print(last); time.sleep(10)
    raise SystemExit("gemini failed: " + str(last))


done = series.get("parts", [])
first = len(done) + 1
queued = [f"nobody/queue/part{n}.json" for n in range(first, first + N)]
USE_QUEUE = all(os.path.exists(q) for q in queued)
print("using hand-written queue" if USE_QUEUE else "writing with Gemini")
prompt = f"""You write a viral first-person POV horror Shorts series for the YouTube channel "Nobody Leaves".
Style: like the TikTok/YouTube "POV: you are stuck at school" cartoon horror stories. Second person ("you"), short punchy lines,
suspense, text messages on your phone, knocks, voices from the hallway, something wrong that slowly gets worse. Every part
ends on a hard cliffhanger. No gore, no weapons, no shootings or school-violence themes, no self-harm; it is supernatural /
mystery suspense that a 13+ audience can watch. Simple English.

SERIES BIBLE:
{json.dumps(series["bible"], indent=1)}

PARTS SO FAR (continue directly from the last one):
{json.dumps(done[-8:], indent=1) if done else "none yet - this is the start"}

Write the next {N} parts: Part {first} to Part {first + N - 1}. Each part is ONE Short of 24-32 seconds:
- 6 to 8 segments, 60-85 spoken words in total.
- Segment 1 is a hook in under 2 seconds that also reminds what happened ("The thing in the hallway knows your name.").
- The last segment is the cliffhanger, with sfx "hit".
- Only this set exists (it is all one 3D scene): Room 214 classroom (desks, board saying DETENTION, wall clock, windows on the
  left, one door with a small window, red EXIT sign above it) and the long school hallway outside with lockers and an EXIT door at
  the end. The figure ("it") can only be seen standing behind the little door window (acts {{"FIGURE": "window"}}) - never show it
  anywhere else. Phones: you can read and send texts (phone chat). Other characters are only voices: texts on the phone, or a voice
  "FROM THE HALLWAY"/the school speaker. You never leave the room in these parts unless the bible says otherwise.

FORMAT: return JSON: {{"parts": [ {{"title": "...", "summary": "2 sentences of what happened, for continuity", "segments": [...] }}, ... ]}}
- title: curiosity title under 60 characters, no part number (it is added), no emojis.
- Each segment: {{"who": "N" (narrator) or a cast key, "text": "...", "cam": one of {list(CAMS)}, "light": one of {LIGHTS},
  optional "sfx": list from {SFX}, optional "phone": {{"from": name, "clock": "h:mm", "msgs": [["in"|"out", "text"], ...]}} (msgs is the
  WHOLE chat so far in this part, the new ones last; use cam pov_phone with it), optional "tag": "FROM THE HALLWAY" or "SCHOOL SPEAKER"
  (when a non-narrator voice speaks), optional "time": {{"t": "TUESDAY · 4:07 PM", "s": "Room 214 · Detention"}} only on segment 1,
  optional "acts": {{"FIGURE": "window"}} (only with cam door_window or door_window_close, light dark or flicker)}}.
- Cast keys you may use for "who": {list(series["cast"])} - {json.dumps({k: v.get("role", "") for k, v in series["cast"].items()})}.
- Cameras: {json.dumps(CAMS)}.
- Use the light to tell the mood: day/evening at first, flicker when something is wrong, dark when it is scary.
Example of one part (format only, do not copy it): {json.dumps(example["segments"])}
"""
if USE_QUEUE:
    txt = json.dumps({"parts": [json.load(open(q)) for q in queued]})
else:
  txt = call({"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}})
data = json.loads(re.sub(r"^```(json)?|```$", "", txt.strip()))
parts = data["parts"][:N]
assert len(parts) == N, len(parts)


def clean(seg):
    s = {k: seg[k] for k in ("who", "text", "cam", "light", "sfx", "phone", "tag", "time", "acts", "clock") if k in seg}
    if s.get("who") not in series["cast"]:
        s["who"] = "N"
    if s.get("cam") not in CAMS:
        s["cam"] = "pov_door"
    if s.get("light") not in LIGHTS:
        s["light"] = "evening"
    s["sfx"] = [x for x in s.get("sfx", []) if x in SFX]
    if s.get("acts"):
        a = {}
        if s["acts"].get("FIGURE") and s["cam"] in ("door_window", "door_window_close"):
            a["FIGURE"] = "window"
        if s["acts"].get("DOOR"):
            a["DOOR"] = "handle"
        s["acts"] = a
        if not a:
            del s["acts"]
    if s.get("phone"):
        s["cam"] = "pov_phone"
        if "ding" not in s["sfx"] and "buzz" not in s["sfx"]:
            s["sfx"].append("ding")
    return s


for k, p in enumerate(parts):
    num = first + k
    segs = [clean(x) for x in p["segments"]][:9]
    if "hit" not in segs[-1]["sfx"]:
        segs[-1]["sfx"].append("hit")
    title = re.sub(r"\s+", " ", p["title"]).strip()[:60]
    story = {"style": "pov", "series": series["name"], "part": num,
             "title": f"{title} (Part {num}) #shorts",
             "description": f"{p['summary']}\n\nPart {num + 1} drops soon. Subscribe so you don't miss it.\n\n"
                            "This story is fiction, made with AI-assisted animation and voices.\n\n"
                            "#horrorstory #scarystories #pov #animation #storytime",
             "tags": series["tags"] + [f"part {num}"],
             "cast": series["cast"], "segments": segs}
    json.dump(story, open(f"work/p{k + 1}.json", "w"), indent=1)
    done.append({"part": num, "title": title, "summary": p["summary"]})
    print(f"Part {num}: {title} | {len(segs)} segs | {sum(len(s['text'].split()) for s in segs)} words")
series["parts"] = done
json.dump(series, open("work/series.json", "w"), indent=1)
