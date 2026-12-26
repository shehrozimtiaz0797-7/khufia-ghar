"""What people type into YouTube right now, as extra tags (owner, 26 Dec 2026: "jo top viral worldwide use horahy wo b use karo").
plus(tags, niche): the video's own tags, then up to 8 live YouTube search suggestions from 9 countries that fit the video. Free, no key.
Only plain words pass (no games, films, songs, brands, other channels). Any problem = the video's own tags, never an error."""
import json, re, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

LANDS = ['US', 'GB', 'IN', 'PK', 'PH', 'ID', 'BR', 'CA', 'AU']
PLAIN = set("""horror scary creepy story stories animated animation animations short shorts video videos pov text message messages texting would you
survive what do in this situation if the a an of to at and with your my night shift 3am funny comedy stickman stick figure skit skits cartoon
cartoons fail fails moments dad son family home house new twist english""".split())
_w = lambda t: re.sub(r'[^a-z0-9 ]', ' ', t.lower()).split()
cost = lambda L: sum(len(t) + (2 if ' ' in t else 0) + 1 for t in L)


def _ask(q, gl):
    try:
        u = f'https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=en&gl={gl}&q=' + urllib.parse.quote(q)
        return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=8).read().decode('utf8', 'ignore'))[1]
    except Exception: return []


def hot(seeds, n=8):
    jobs = [(i, q, gl) for i, q in enumerate(seeds) for gl in LANDS]; votes = {}
    with ThreadPoolExecutor(9) as ex: res = list(ex.map(lambda j: _ask(j[1], j[2]), jobs))
    for (i, q, gl), L in zip(jobs, res):
        base = set(_w(q))
        for pos, s in enumerate(L):
            w = _w(s)
            if not re.fullmatch(r'[ -~]{4,48}', s) or len(set(w)) < len(w) or not all(x in base or x in PLAIN for x in w) or not all(x in w for x in base if x not in PLAIN): continue
            votes[s] = votes.get(s, 0) + 10 - min(pos, 9)
    return sorted(votes, key=lambda s: -votes[s])[:n]


def plus(tags, niche, own_seeds=2):
    tags = [str(t).strip() for t in tags or [] if str(t).strip()]
    try:
        h = hot([t for t in tags if ' ' in t][:own_seeds] + list(niche))
        if h: print('searched worldwide now:', ' | '.join(h))
        out, seen = [], set()
        for t in tags[:14] + h:
            if t.lower() in seen or cost(out + [t]) > 470: continue
            seen.add(t.lower()); out.append(t)
        return out
    except Exception as e:
        print('no worldwide searches:', type(e).__name__); return tags[:15]
