"""Upload one Nobody Leaves Short with the channel's own OAuth token (not Composio, so its quota is separate).
Private + publishAt (YouTube makes it public at that time). If the time is already (almost) past, it goes public now.
usage: python nobody/upload.py final.mp4 story.json 2026-12-16T15:00:00Z
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, NL_YT_REFRESH_TOKEN"""
import datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request

video, story_path, publish_at = sys.argv[1], sys.argv[2], sys.argv[3]
st = json.load(open(story_path))
data = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                               "refresh_token": os.environ["NL_YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data))["access_token"]
H = {"Authorization": f"Bearer {tok}"}

ch = json.load(urllib.request.urlopen(urllib.request.Request(
    "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", headers=H)))
name = ch["items"][0]["snippet"]["title"] if ch.get("items") else "?"
print("channel:", name)
if "nobody" not in name.lower():
    raise SystemExit(f"refusing to upload: token belongs to channel '{name}', not Nobody Leaves")

title = st["title"].strip()
if len(title) > 95:
    title = title[:92] + "..."
when = dt.datetime.fromisoformat(publish_at.replace("Z", "+00:00"))
status = {"privacyStatus": "private", "publishAt": publish_at, "selfDeclaredMadeForKids": False}
if when < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=20):
    status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
tags_ = st.get("tags", [])[:15]
try:   # 26 Dec: also what people search worldwide now
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import searched; tags_ = searched.plus(tags_, ['animated horror stories', 'pov horror stories', 'horror shorts', 'scary stories animated'])
except Exception as e: print('own tags only:', e)
meta = {"snippet": {"title": title, "description": st.get("description", ""), "tags": tags_,
                    "categoryId": "24", "defaultLanguage": "en", "defaultAudioLanguage": "en"}, "status": status}
size = os.path.getsize(video)
req = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                             json.dumps(meta).encode(), {**H, "Content-Type": "application/json; charset=UTF-8",
                                                         "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"})
try:
    loc = urllib.request.urlopen(req).headers["Location"]
except urllib.error.HTTPError as e:
    raise SystemExit("upload start failed: %s %s" % (e.code, e.read().decode()[:600]))
res = json.load(urllib.request.urlopen(urllib.request.Request(loc, open(video, "rb").read(), {"Content-Type": "video/mp4"}, method="PUT"), timeout=900))
print("UPLOADED", res["id"], res["status"].get("privacyStatus"), res["status"].get("publishAt"), title)
with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
    f.write(f"- {title} -> https://youtu.be/{res['id']} ({res['status'].get('publishAt') or 'public now'})\n")
open(video + ".id", "w").write(res["id"])
