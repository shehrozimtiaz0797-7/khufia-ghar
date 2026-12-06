"""Upload one Short to YouTube as private with a scheduled publish time.
Usage: python upload.py video.mp4 story.json "2026-12-07T16:30:00Z"
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN"""
import json, os, sys, urllib.request, urllib.parse

video, story_path, publish_at = sys.argv[1], sys.argv[2], sys.argv[3]
st = json.load(open(story_path))


def token():
    data = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                   "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data))["access_token"]


title = st["title"].strip()
if len(title) > 90:
    title = title[:87] + "..."
tags = [t for t in (st.get("tags") or []) if t][:15] + ["days left", "survival story", "what would you do", "shorts"]
desc = (st.get("description", "").strip() + "\n\n"
        "What would YOU do? Tell us in the comments.\n"
        "New survival story every day - subscribe to Days Left.\n\n"
        "#shorts #survival #whatwouldyoudo #animation #story")
meta = {"snippet": {"title": title, "description": desc, "tags": tags, "categoryId": "24", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": "private", "publishAt": publish_at, "selfDeclaredMadeForKids": False, "embeddable": True}}
tok = token()
size = os.path.getsize(video)
req = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                             json.dumps(meta).encode(), {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                                                          "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"})
loc = urllib.request.urlopen(req).headers["Location"]
up = urllib.request.Request(loc, open(video, "rb").read(), {"Content-Type": "video/mp4"}, method="PUT")
res = json.load(urllib.request.urlopen(up, timeout=600))
print("UPLOADED", res["id"], res["status"].get("publishAt"), title)
with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
    f.write(f"- {title} -> https://youtu.be/{res['id']} (publishes {publish_at})\n")
open("uploaded_id.txt", "w").write(res["id"])
