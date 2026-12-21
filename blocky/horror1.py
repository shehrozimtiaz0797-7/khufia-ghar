"""Horror short #1 for the blocky-3D story channel (21 Dec 2026). Original story."""

VOICE = "en-US-AndrewMultilingualNeural"
RATE = "+0%"
PITCH = "-4Hz"
TITLE = "Mom Called Me Downstairs at 2 AM... 😨"

# "voice"/"rate"/"pitch"/"fx" per shot are optional (fx "far" = distant echo)
THING = {"voice": "en-US-AriaNeural", "rate": "-12%", "pitch": "-10Hz", "fx": "far"}

SHOTS = [
    {"id": "ext_house",    "text": "My mom works the night shift. So every night, I'm home alone."},
    {"id": "bed",          "text": "Last night, at 2 AM, I heard her calling me from downstairs."},
    dict(id="stairs_empty", text="Sweetie? Come down here. I need your help.", **THING),
    {"id": "phone1",       "text": "Then my phone buzzed. A text from Mom. I'm still at work. Don't go downstairs."},
    {"id": "stairs_thing", "text": "I looked down the stairs. Something was standing there, in the dark."},
    {"id": "thing_close",  "text": "It was wearing my mom's clothes. But it was way too tall."},
    {"id": "run_lock",     "text": "I ran back to my room and locked the door."},
    {"id": "knock",        "text": "Then it knocked. Three times."},
    {"id": "phone2",       "text": "My phone buzzed again. I'm home, sweetie. Why is the door locked? Follow for part two."},
]

PAD = 0.5

KEYWORDS = {"alone", "2", "downstairs", "sweetie", "help", "don't", "dark", "tall", "locked", "knocked", "three", "home", "door", "two", "mom"}

# sound events: (shot, fraction, kind)
SFX = [
    ("ext_house", 0.0, "musicbox"),
    ("bed", 0.0, "drone"),
    ("phone1", 0.02, "buzz"),
    ("stairs_thing", 0.35, "sting"),
    ("thing_close", 0.0, "sting"),
    ("run_lock", 0.0, "slam"),
    ("run_lock", 0.1, "heartbeat"),
    ("knock", 0.22, "knock"),
    ("knock", 0.36, "knock"),
    ("knock", 0.50, "knock"),
    ("phone2", 0.02, "buzz"),
    ("phone2", 0.45, "sting"),
]

# Notes:
# - Story is original. The "thing" is an original creature design (tall, glowing eyes, wide grin).
# - Rendered by blocky/horror_build.py (sets: house exterior, bedroom, stairs, phone close-up).
