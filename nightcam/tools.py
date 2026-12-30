"""Small tools of the night camera Shorts (owner 31 Dec 2026: "hn thek hai chala do asy he style").
  python nightcam/tools.py voice ITEM.json OUT_DIR     Edge voice with the time of every word
  python nightcam/tools.py plates ITEM.json            which room pictures this item needs (one "room state" per line)
  python nightcam/tools.py plan MOST ITEM DRY          which items go to which free slot (JSON for the workflow). Only items with "ok": true, lowest n first, each once
  python nightcam/tools.py story ITEM.json OUT.json    title, description and tags for nobody/upload.py
  python nightcam/tools.py done ITEM VIDEO_ID AT       one line for the history"""
import json, os, sys
CMD = sys.argv.pop(1)
if CMD == 'voice':
    import asyncio, time, edge_tts
    it = json.load(open(sys.argv[1])); L = [s['text'] for s in it['shots']]; O = sys.argv[2].rstrip('/') + '/'; os.makedirs(O, exist_ok=True)
    async def go(voice):
        out = []
        for i, t in enumerate(L):
            w = []
            with open(O + 's%d.mp3' % i, 'wb') as f:
                async for c in edge_tts.Communicate(t, voice, rate='-2%', pitch='-10Hz', boundary='WordBoundary').stream():
                    if c['type'] == 'audio': f.write(c['data'])
                    elif c['type'] == 'WordBoundary': w.append([c['text'], c['offset'] / 1e7, c['duration'] / 1e7])
            assert w, 'no words'; out.append({'text': t, 'words': w})
        json.dump(out, open(O + 'words.json', 'w'))
    for v in ['en-US-ChristopherNeural'] * 3 + ['en-US-AndrewNeural', 'en-GB-RyanNeural'] * 2:
        try: asyncio.run(go(v)); print('voice', v); break
        except Exception as e: print(v, type(e).__name__, str(e)[:100]); time.sleep(8)
    else: raise SystemExit('no voice')
if CMD == 'plates':
    it = json.load(open(sys.argv[1])); print('\n'.join(sorted({'%s %d' % (c['room'], q) for c in it['cams'] for q in c['seq']} | {'desk %d' % q for q in it['cam4']['seq']})))
if CMD == 'plan':
    import datetime as dt, glob
    most, only, dry = int(sys.argv[1] or 4), sys.argv[2].strip(), sys.argv[3] == 'true'
    if dry: print(json.dumps([{'item': i, 'at': '', 'k': n + 1} for n, i in enumerate(only.split(',')) if i])); sys.exit()
    now = dt.datetime.now(dt.timezone.utc); hist = [h for h in json.load(open('history.json')) if str(h.get('id', '')).startswith('nc-') and h.get('video')]; used = {h['id'] for h in hist}; taken = {h.get('publishAt') for h in hist}
    items = sorted((json.load(open(p)) for p in glob.glob('nightcam/items/*.json')), key=lambda x: (x.get('n', 999), x['id'])); free = []
    for d in range(0, 3):
        for h in (1, 3, 13, 23):   # 9 AM, 11 AM, 9 PM, 7 AM Malaysia
            t = (now + dt.timedelta(days=d)).replace(hour=h, minute=0, second=0, microsecond=0); x = t.strftime('%Y-%m-%dT%H:%M:%SZ')
            if now + dt.timedelta(minutes=60) < t < now + dt.timedelta(hours=38) and x not in taken: free.append(x)
    todo = [i['id'] for i in items if i.get('ok') and i['id'] not in used and (not only or i['id'] in only.split(','))]
    print(json.dumps([{'item': a, 'at': b, 'k': n + 1} for n, (a, b) in enumerate(zip(todo, sorted(free)))][:most]))
if CMD == 'story':
    it = json.load(open(sys.argv[1])); ht = ' '.join('#' + ''.join(c for c in k if c.isalnum()) for k in it['keywords'][:4])
    json.dump({'title': it['title'], 'tags': it['keywords'] + ['horror shorts', 'scary videos', 'night guard horror', 'creepy camera footage', 'nobody leaves'],
               'description': it['hook'] + '\n\nWhich camera scared you most? Write 1, 2, 3 or 4 in the comments. 👇\nNew night camera horror every day. Subscribe if you dare to watch the next shift.\n\nThe story is fiction. All pictures are original 3D animation, no real camera footage. The voice is an AI voice.\n\n#horror #scary ' + ht + ' #shorts'}, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
if CMD == 'done':
    it = json.load(open('nightcam/items/%s.json' % sys.argv[1])); json.dump({'id': it['id'], 'title': it['title'], 'theme': it['hook'], 'voice': 'en-US-AndrewNeural', 'video': sys.argv[2], 'publishAt': sys.argv[3]}, sys.stdout, ensure_ascii=False)
