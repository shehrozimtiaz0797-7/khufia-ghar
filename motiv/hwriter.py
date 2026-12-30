"""Write N standalone POV horror Shorts for Nobody Leaves with Gemini (scene/event vocabulary of horror.py).
usage: python hwriter.py N history.json out_dir      Env: GEMINI_API_KEY"""
import json, os, random, re, sys, time, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from horror import EVENTS

N = int(sys.argv[1]); hist = json.load(open(sys.argv[2])) if os.path.exists(sys.argv[2]) else []; out = sys.argv[3]
os.makedirs(out, exist_ok=True)
KEY = os.environ["GEMINI_API_KEY"]; API = "https://generativelanguage.googleapis.com/v1beta"
VOICES = ["en-US-AndrewNeural", "en-US-GuyNeural", "en-US-ChristopherNeural", "en-US-EricNeural"]
SCENES = {
    "room": "you alone at a desk under a lamp in a dark room/classroom/office (board, clock, window). events: none, flicker (lamp flickers), dark (lamp dies, two eyes appear behind you), eyes (eyes appear in the dark corner)",
    "phone": "close-up of you reading texts on your phone. needs \"phone\": {\"from\": name, \"msgs\": [[\"in\"|\"out\", text], ...]} = the WHOLE chat so far (max 5, each under 9 words); event none",
    "door": "a closed door with a small window, seen from inside. events: none, knock (someone knocks), eyes (glowing eyes in the door window), handle (the handle slowly turns)",
    "hallway": "a long dark corridor with ceiling lights (school, hotel, hospital, office, apartment). events: none, lights_out (lights die one by one and a tall dark figure gets closer), figure (a tall figure stands far away)",
    "road": "driving at night on an empty road through dark woods with streetlights. events: none, lights_out (streetlights die one by one, a figure stands in the road, closer each time), figure (a figure stands far down the road)",
    "bedroom": "you in bed at night, moonlit window, a closet door. events: none, closet (the closet door creaks open, eyes inside), figure (a tall dark figure stands at the foot of your bed), eyes (eyes under the bed)",
    "house": "a house at night seen from outside, lit windows, moon. events: none, lights_out (the windows go dark one by one, then eyes in a dark window), figure (a dark figure standing in the front yard), eyes (eyes in a dark window)",
    "mirror": "you facing a bathroom mirror. events: none, smile (your reflection smiles and its eyes glow - you don't), flicker (bathroom light flickers)",
    "stairs": "looking down basement stairs into darkness, one hanging bulb. events: none, flicker (bulb flickers), eyes (eyes at the bottom), figure (something climbs up toward you)",
}
THEMES = ["home alone at night", "babysitting", "night shift at a store", "sleepover at a friend's house", "night drive home",
          "staying late at school", "new apartment", "grandma's old house", "hotel room on a trip", "hospital night shift",
          "power outage in a storm", "a text from someone who is dead", "a rule you must not break", "a voice that copies someone you love",
          "the neighbor who never sleeps", "a door that should be locked", "a phone call at 3 AM", "the basement you are told not to open",
          # 19 Dec trend research (YouTube search, last 7 days): "Hat Man, the Mimic & Baba Yaga vs the Sandman" 491K, Malayalam
          # "Don't answer even if Mom calls!" 608K, Hindi animated ghost stories 600-735K; our best Short is a phone/message one (Part 4: 729)
          "sleep paralysis and a tall shadow in a hat at the foot of your bed", "Mom calls your name from the kitchen, but she just texted she is still at work",
          "a winter storm night and slow knocking from outside in the snow", "a sound downstairs on Christmas Eve that is not your family",
          # 20 Dec trend research (YouTube search, Shorts of the last 7 days): the "double" of a family member is the top idea
          # across languages ("Mama kocht in der Kueche... aber Mama klopft am Fenster" 59K, "I held my mom's hand in the dark...
          # it wasn't her" 50K, Indonesian "Tiara yang Kugandeng... Bukan Tiara?!" 45K); Indonesian POV Shorts that end on a
          # choice ("STOP button or pull your brother?" 153K, "start again or get out and run?" 53K). Our best: Part 4 (a
          # message) 930 and Part 9 (front door left unlocked) 650.
          "Mom is cooking in the kitchen, but Mom is also knocking on your window", "you hold your mom's hand in the dark, then she calls you from upstairs",
          "your car dies on an empty road at night and someone walks toward it", "your little brother says someone else sleeps in his room",
          # 21 Dec trend research (YouTube search, Shorts since 14 Dec, by views): Indonesian "POV: invited to play music at a
          # ghost pavilion at midnight" 1.2M + "the guests are all here... the singer turned to me" 472K, Malayalam "don't stop
          # your car on this mountain road at night" 996K, Telugu "who is on the 13th floor?" 640K, Hindi "witch under the bed"
          # 684K, Indonesian "Mom, don't turn around, there is a man behind you, only visible on the phone camera" 37K,
          # "POV: when the music stops, don't move" 75K. Original stories, nothing copied.
          "you play music at a midnight party, and the guests are not alive", "the elevator stops at a floor your building does not have",
          "your phone camera shows someone standing behind your mom", "the store music stops and a voice says do not move",
          "something under your bed whispers your name after lights out",
          # 22 Dec trend research (YouTube search, Shorts since 15 Dec): "6 Rules to Survive Krampus" 37K, "POV: The Entire
          # Classroom Freezes... Except You" 32K, "Mom Said NEVER Hide Under The Bed" 6K / 1 day, "Your Mom Only Moves When You
          # Blink" 5K, "POV: the same man is in every photo of your life" 3.9K, Hindi "2 AM, Mummy at the door... and on the
          # phone too" 3.3K / 1 day. Our Mom-double Shorts are still the best (Part 14 735, Part 15 642, Part 16 620). Original.
          "your mom only moves when you blink", "the same stranger is in the background of every photo of your life",
          "everyone in the room freezes at midnight except you", "Mom is at the door at 2 AM, and Mom is also on the phone"]
# Christmas week (23-26 Dec): one of the four daily stories is a Christmas Eve / Christmas night story (seasonal searches).
XMAS = ["a sound downstairs on Christmas Eve that is not your family", "a present under the tree has your name in your own handwriting",
        "on Christmas night the family photo on the wall has one extra person in it", "someone keeps knocking to sing carols at 3 AM",
        # 23 Dec trend research (YouTube Shorts since 16 Dec): "Don't get on Santa's nice list" 40K, Krampus rules 40K,
        # "If your Christmas tree ever moves... don't open the last present" 26K, "Mom is inside the snowman" 20K. Original twists.
        "Santa knocks on the front door, but Santa is already inside eating the cookies",
        "every night the snowman in the yard stands a little closer to your window",
        "the last present under the tree is breathing, and it has no name on it",
        "the Christmas tree is in a different corner every morning, and the lights spell your name"]
# 26 Dec trend research (YouTube Shorts since 19 Dec, by views): "December 32 secret" (Telugu Roblox horror) 1.06M, "Dad Told Us
# Never to Let Him In After Ten Nights" 1.6M, "Never Take This Slide" (French) 1.38M, "Never Open the Door on Christmas Night"
# (Indonesian) 966K. New Year week (27 Dec - 1 Jan): one story a day (two on 31 Dec) from these original New Year themes.
NEWYEAR = ["the calendar on your wall shows December 32nd, and nobody else remembers that day",
           "home alone on New Year's Eve, the countdown in the empty apartment next door does not stop at zero",
           "at 11:59 PM a message arrives dated tomorrow: do not go outside to watch the fireworks",
           "every New Year's Eve one more person comes back from the fireworks than went out",
           "the fireworks outside stopped an hour ago, but you can still hear them inside the house",
           # 30 Dec trend research (YouTube Shorts since 23 Dec, by views): "Never Share Your 12 Grapes on New Year's Eve" 67K,
           # "It Got Inside on New Year's Eve (Part 2)" 59K, "POV: You're Lost in the Snow and See THIS" 91K. Original themes:
           "you eat one grape for each midnight bell for luck, but when the twelfth bell ends there is still a grape in your hand that you never took",
           "the countdown on TV reaches zero, the room cheers, and every clock in the house quietly goes back to 11:59",
           "walking home through the snow after the New Year party, you pass the same lit window three times, and someone inside waves each time"]
# 24-25 Dec (Christmas Eve / Day, when Christmas horror searches peak): 1 HOT + 2 Christmas + 1 other story.
# 21 Dec: our own numbers favor home / family-double / phone-and-door themes (Part 4 message 934, Part 9 front door 855,
# Part 6 bell 818, Part 14 Mom cooking 709 in 8 h, Part 8 3 AM call 634) over places away from home (ward B 182, apartment
# 277, babysitting 317, hotel 364, winter storm 91). Two of the four daily stories now come from HOT.
HOT = ["a text from someone who is dead", "a voice that copies someone you love", "a door that should be locked", "a phone call at 3 AM",
       "your little brother says someone else sleeps in his room", "something under your bed whispers your name after lights out",
       "the same stranger is in the background of every photo of your life", "everyone in the room freezes at midnight except you",
       "the elevator stops at a floor your building does not have", "your reflection blinks a second after you do",
       "Dad comes home from work, but Dad's car is not in the driveway", "your best friend is at the door, but she is also on video call with you",
       # 24 Dec trend research (YouTube Shorts since 17 Dec, by views): the top animated horror Shorts are rule-warning stories
       # ("Never Look Under His Bed...", "Never Let Your Daughter Inside...", "If Your Bed Ever Follows You To The Bathroom...
       # GO BACK TO SLEEP"). Original rule themes in that spirit:
       "the note taped inside your new closet says never open it after the hallway light turns off",
       "the babysitting rules say never answer if the kids call you from the attic",
       "if the TV ever turns on by itself at 3 AM, do not look at what it shows",
       # 27 Dec trend research (YouTube Shorts since 20 Dec, by views): "TOWN RULES: Dont get in the CAR... Part 1" 915K,
       # "In this town, every child is taught one rule" 118K, "Rule #21: ... Count Hers" 100K, "Break a Rule, You Die" 233K.
       # A town with one strange rule, and a list of rules where ONE line is fake, work best. Original themes:
       "in your small town every child learns one rule: never get into a car that stops without its headlights on",
       "the night guard's checklist has nine rules, but he only wrote eight, and you do not know which one is fake",
       "in your town, when the church bell rings thirteen times, everyone must be inside and silent until morning",
       "the new neighbor's welcome note lists house rules for your own house",
       # 28 Dec trend research (YouTube Shorts since 21 Dec, by views): "Never Answer an Unknown Caller at Night" 9.9K, Filipino folk
       # warning "Tabi-Tabi Po" 10.5K, a woman crying by the river 1.3K, our competitor note: a phone notice that cannot be true
       # (Fake Text Horror ~5x its usual). Original themes in that spirit (no named legends, no copied scripts):
       "an unknown number calls every night at 2:13 AM, and tonight the voicemail is in your own voice",
       "your grandmother told you to always say excuse me when you walk past the old tree at night; tonight you forgot",
       "you were sick in bed all day, but your phone says 9,412 steps today and the route goes round and round your bed",
       "on the walk home you hear someone crying by the river, and the crying only moves when you stop walking",
       # 29 Dec trend research (YouTube Shorts since 22 Dec, by views): "POV: You're the Only One Who Left No Footprints" 697K,
       # Malayalam "never shine a torch into this well at night" 2.1M, Arabic "don't sleep on my pillow" 2.9M, "POV: You Have
       # 3 Seconds To Answer Her" 151K; snow is trending (Japan snow, winter storms); competitor note 29 Dec: a neutral desk or
       # device states a fact that puts a second person in YOUR room. Original themes in that spirit (no copied scripts):
       "fresh snow fell all night, and one line of footprints comes out of the woods and stops under your window, none go back",
       "your grandfather said never shine a light down the old well after dark; tonight your torch slips from your hand",
       "night clerk of an empty hotel: the phone rings with a noise complaint about room 12, from room 12, and its only key hangs behind you",
       "a stranger on your porch asks you one question, and you have three seconds to answer before the porch light goes out",
       "the smart speaker in your bedroom says goodnight to two people, and you live alone"]
# 23 Dec: views of the Mom-double stories fell (Part 20 327, 21 239, 22 only 80 in 10 h) after 8 Mom stories in a row.
# Keep at most ONE Mom story per day and only every other day; give the other family members / places a turn.
MOM = ["Mom calls your name from the kitchen, but she just texted she is still at work",
       "Mom is cooking in the kitchen, but Mom is also knocking on your window", "you hold your mom's hand in the dark, then she calls you from upstairs",
       "your phone camera shows someone standing behind your mom", "your mom only moves when you blink", "Mom is at the door at 2 AM, and Mom is also on the phone"]

def call(prompt):
    for m in ["gemini-flash-latest", "gemini-pro-latest", "gemini-flash-lite-latest", "gemini-2.5-flash"]:
        for t in range(3):
            try:
                body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 1.1, "responseMimeType": "application/json"}}
                req = urllib.request.Request(f"{API}/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"})
                return json.load(urllib.request.urlopen(req, timeout=240))["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                print(m, e.code, e.read().decode()[:200])
                if e.code == 404: break
                time.sleep(15 * (t + 1))
            except Exception as e:
                print(m, e); time.sleep(10)
    raise SystemExit("gemini failed")

recent = [h.get("title", "") for h in hist[-60:]]
HOT = [t for t in HOT if "mom" not in t.lower()]
hot = random.sample(HOT, min(len(HOT), (N + 1) // 2))
if "12-23" <= time.strftime("%m-%d", time.gmtime()) <= "12-26" and N > 1:
    nx = 2 if "12-24" <= time.strftime("%m-%d", time.gmtime()) <= "12-25" and N > 3 else 1
    hot = hot[:-1] + random.sample(XMAS, nx)
_md = time.strftime("%m-%d", time.gmtime())
if (_md >= "12-27" or _md <= "01-01") and _md[:2] in ("12", "01") and N > 1:
    hot = hot[:-1] + random.sample(NEWYEAR, 2 if _md == "12-31" and N > 3 else 1)
# 24 Dec: owner "koi channel kamzor na nazar aye" -> the Mom-double series is retired (views fell to 80-240);
# fresh worldwide horror ideas instead. (MOM list kept only for reference.)
pool = [t for t in THEMES if t not in hot and "mom" not in t.lower()]
themes = hot + random.sample(pool, N + 2 - len(hot))   # 23 Dec: write 2 extra, keep the N with the strongest hooks
random.shuffle(themes)
prompt = f"""You write viral standalone POV horror Shorts for the YouTube channel "Nobody Leaves" (cinematic stickman animation, narrator voice).
Write {len(themes)} DIFFERENT complete stories, one per theme: {json.dumps(themes)}.
Each story is ONE Short of 24-32 seconds, second person ("you"), simple English, short punchy lines:
- 6 to 8 segments, 50-70 spoken words in total (the Short must stay under 30 seconds), each segment ONE short sentence of at most 11 words.
- Segment 1 is a hook that makes people stay (a rule, a strange fact, a time). Give segment 1 a "label" like "3:07 AM · YOUR ROOM".
  Segment 1 must start with "You" or a time/number, name what is at stake (never, before, dead, lose) and leave a question open,
  for example "You have 3 minutes before the last train leaves, but the driver is already gone."
- Slow-burn: something small and wrong, then worse, then a twist in the LAST segment that is scary and makes people comment/rewatch.
- In stories 2 and 4 the twist is followed by one extra final segment that asks the viewer a two-option choice, like
  "Open the door or hide? Comment A or B." (choice endings get the most comments on POV horror Shorts right now).
- No gore, no weapons, no violence against people, no self-harm, nothing sexual. Supernatural suspense for 13+.
- Each segment picks ONE scene and ONE event from this list (use 3 to 5 different scenes per story, events must match the scene):
{json.dumps(SCENES, indent=1)}
- Titles: every story gets a "POV:" title in the second person, e.g. "POV: The peephole in your new apartment" (27 Dec: the
  25-26 Dec A/B test ended; POV titles had 150-406 views, rule-warning and plain titles 1-78 at the same age). A rule may be
  inside the POV title ("POV: Never ignore Dad's bedtime rule"). The title must match what really happens in that story.
- No Mom stories (that series is finished); use other people (Dad, grandma, a sister, a best friend, a teacher, a neighbor, a stranger).
- Do not reuse these recent titles or their ideas: {json.dumps(recent)}
Return JSON: {{"stories": [{{"title": "curiosity title under 55 chars in the style asked above, no emojis", "summary": "one sentence",
 "segments": [{{"text": "...", "scene": "...", "event": "...", "label": "optional, only on segment 1", "phone": "only for scene phone"}}]}}]}}"""
data = json.loads(re.sub(r"^```(json)?|```$", "", call(prompt).strip()))
stories = data["stories"]
# 23 Dec: hook + title quality gate (tools/ytkit = Jakeschincariol/youtube-agent-skill, MIT). Keep the N best.
try:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "ytkit"))
    from check import check as _yt
    def _q(st):
        segs = st.get("segments") or [{}]
        r = _yt(segs[0].get("text", ""), st.get("title", ""))
        return 0.75 * r.get("hook_score", 0) + 0.25 * r.get("title_score", 0)
    for st in stories: print("quality", round(_q(st)), "|", st.get("title"), "|", (st.get("segments") or [{}])[0].get("text"))
    keep = sorted(range(len(stories)), key=lambda k: -_q(stories[k]))[:N]
    stories = [stories[k] for k in sorted(keep)]; themes = [themes[k] for k in sorted(keep)] if len(themes) >= len(data["stories"]) else themes
except Exception as e:
    print("quality gate skipped:", e)
stories = stories[:N]
assert len(stories) == N, len(stories)
for i, st in enumerate(stories):
    segs = []
    for s in st["segments"][:10]:
        sc = s.get("scene") if s.get("scene") in EVENTS else "room"
        ev = s.get("event") if s.get("event") in EVENTS[sc] else "none"
        g = {"text": re.sub(r"\s+", " ", s["text"]).strip(), "scene": sc, "event": ev}
        if s.get("label") and not segs: g["label"] = str(s["label"])[:34].upper()
        if sc == "phone":
            ph = s.get("phone") if isinstance(s.get("phone"), dict) else {}
            msgs = [[m[0] if m[0] in ("in", "out") else "in", str(m[1])[:60]] for m in ph.get("msgs", []) if isinstance(m, list) and len(m) == 2]
            if not msgs: g["scene"], g["event"] = "room", "none"
            else: g["phone"] = {"from": str(ph.get("from", "Unknown"))[:18], "msgs": msgs[-5:]}
        segs.append(g)
    title = re.sub(r"\s+", " ", st["title"]).strip()
    if len(title) > 58:   # 27 Dec: a cut at 58 letters published "...room at the end of th"; cut at a word and drop a dangling small word
        title = title[:59].rsplit(" ", 1)[0]
        while title.split()[-1].lower().strip(",.:;") in ("the", "a", "an", "of", "at", "in", "on", "to", "and", "or", "your", "with", "for", "from"):
            title = title.rsplit(" ", 1)[0]
        title = title.rstrip(",.:;-")
    story = {"title": f"{title} 😨 #shorts", "summary": st.get("summary", ""),
             "description": f"{st.get('summary', '')}\n\nWould you survive? Tell us in the comments.\nFollow for a new scary story every day.\n\n"
                            "This story is fiction, made with AI-assisted animation and voices.\n\n#horrorstory #scarystories #pov #animation #storytime #shorts",
             "tags": ["horror story", "scary stories", "pov", "animated horror", "stickman", "nobody leaves", "creepy", "storytime", "horror shorts", "scary"],
             "voice": VOICES[(len(hist) + i) % len(VOICES)], "theme": themes[i], "segments": segs}
    json.dump(story, open(f"{out}/s{i + 1}.json", "w"), indent=1, ensure_ascii=False)
    print(f"story {i + 1}: {title} | {len(segs)} segs | {sum(len(s['text'].split()) for s in segs)} words | {story['voice']}")
