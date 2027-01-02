# Nobody Leaves - night cameras (the only style of this channel since 31 Dec 2026)

A night watchman looks at three cameras. Each time the picture breaks, something has changed (a red ring shows where). Then camera four, which should not exist: the twist. 30-36 seconds, green night camera look, one male voice.
Owner: "hn thek hai chala do asy he style mujh grow chaye channels" and "no body and blocky par b aj sari new style ki lagy videos". The old stickman stories (motiv/, nlh-daily.yml) are over.

## How it runs (no Claude needed)
`.github/workflows/nightcam.yml` twice a day: next items with `"ok": true` (lowest `n`) -> free slots 7, 9, 11 AM and 9 PM Malaysia of the next 38 hours -> room pictures (cam.py), voice, film (film.py), upload (scheduled), history.json on branch nlh-out. Every film is on branch `nc/<id>`; Facebook, Instagram and TikTok take it from there (empire-maps-social).
`dry: true` + `item: id` only renders. LOOK at sheet.jpg on branch `nc/<id>`, then set `"ok": true`.

## Rooms and states (cam.py) - state 0 is always the normal room
| room | states |
|---|---|
| hallway | 1 a door is open, the tall shape stands there |
| nursery | 1 the rocking chair has turned round, a doll sits on it |
| stairs | 1, 2, 3 the shape comes up the stairs |
| garage | 1 behind a pillar, 2 lamps off, close |
| classroom | 1 chairs turned round, the board says BEHIND YOU, 2 the shape at the board |
| laundry | 1 machine four open, eyes and fingers in it, 2 the shape in the room |
| shop | 1 the dolls have turned round, 2 the blue doll left her place |
| playground | 1 the shape on the right swing, 2 lamp off, close |
| ward | 1 one patient sits up under the sheet, 2 all sit up, 3 the shape in the aisle |
| bedroom2 | 1 eyes and fingers under the child's bed, 2 the shape bends over the bed, 3 close, the child is gone |
| lift | 1 doors half open, eyes and fingers, floor -4, 2 the shape stands in the lit cabin, 3 lamps off, close |
| museum | 0 a tall man in the big painting, 1 the frame is empty, 2 the shape stands in the gallery, 3 lamps off, close |
| station | 0 empty track, 1 a dark train with one open door (ring [612, 950, 120, 260]), 2 the shape in the door, 3 on the platform, lamps off, close |
| cinema | seen from the screen: 0 all seats empty, 1 somebody sits in the third row, 2 in the first row, 3 he stands in front of the seats, lamps off, close |
| desk (camera four) | 0 the watchman from behind, 1 long fingers come from both sides, 2 empty chair, 3 the shape sits in the chair |

## An item: `nightcam/items/nc-NAME.json` (copy the nearest one)
`n`, `ok`, `title` (under 65 characters + " 😨 #shorts", no part numbers), `hook`, `keywords`, `place` (short name of the watch room), `clock` "HH:MM", `cams`: three rooms with `name` (short label) and `seq` (first two rooms: 2 states; third room: 2 to 4 states), optional `at` = word number at which the picture breaks, optional `ring` [x, y, rx, ry], `cam4` {seq: 1 or 2 desk states, name}, `hot` (words in red; matched as parts of words, so never ME, ON or IS alone: ME also colours CAMERA), `shots`: exactly 7 lines: 0 the odd fact or rule (hook in the first sentence), 1-3 "Camera one. ..." with a hint where to look, 4 one short line while the shape comes closer, 5 "And camera four?", 6 the twist.
## Rules
Every video understandable alone. New place, new rule, new twist; never the same three rooms in the same order twice. No blood, no weapons, no dead bodies, nothing sexual, no self-harm, no real places, people or brands, no known horror figures (no mask faces, no blank white face), nobody else's story. New rooms: add them to cam.py in the same way (own function, state 0 normal) and look at the pictures first.
