"""Test story for the new blocky-3D story channel (21 Dec 2026).
Original story. Each shot = one narration line + one camera setup in build.py.
"""

VOICE = "en-US-AndrewMultilingualNeural"   # warm, natural storyteller
RATE = "+4%"
PITCH = "-2Hz"

TITLE = "The Elevator Had a Button That Shouldn't Exist 😨"

SHOTS = [
    {"id": "ext_intro",   "text": "Our apartment building has five floors. At least, that's what everyone thinks."},
    {"id": "elev_in",     "text": "One night, I got in the elevator, and there was a new button."},
    {"id": "press",       "text": "Floor B7. So I pressed it."},
    {"id": "drop",        "text": "The elevator didn't stop. It kept going down, and down, and down."},
    {"id": "doors_open",  "text": "When the doors finally opened, I saw all of my neighbors, standing perfectly still."},
    {"id": "turn",        "text": "Then one of them slowly turned around."},
    {"id": "reveal",      "text": "It was me."},
    {"id": "ending",      "text": "It smiled, walked into the elevator, and pressed five. Follow for part two."},
]

PAD = 0.45   # seconds of silence after every line
