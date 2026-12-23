#!/usr/bin/env python3
"""Quality gate for our Shorts (23 Dec 2026, owner: "jo tumere kam ki cheezy hai wo ly lo").
hookscore.py, title.py, swipe.py and hooks.json come from github.com/Jakeschincariol/youtube-agent-skill (MIT, see LICENSE).

    python3 tools/ytkit/check.py --hook "first spoken line" --title "Title #shorts"
    -> JSON: hook_score (0-100), band (STRONG >=72, WORKABLE >=55, WEAK), weakest property + how to fix it,
             title_score (0-100, '#shorts', hashtags and emojis ignored) and title issues.
Rule used by our writers: rewrite the first line until hook_score >= 55, keep title_score >= 70 where possible.
A high score is not a promise (the author says so); a low score is a reason to rewrite.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hookscore, title as _title

def clean_title(t):
    t = re.sub(r"#\w+", "", t)
    t = re.sub(r"[^\w\s'?!.,:&()\-]", "", t)
    return re.sub(r"\s+", " ", t).strip()

def check(hook=None, title=None):
    out = {}
    if hook:
        parts, verdict, name, hits = hookscore.score(hook)
        low = min(parts, key=parts.get)
        out.update(hook=hook, hook_score=verdict, band=hookscore.band(verdict), weakest=low, fix=hookscore.FIX[low],
                   properties=parts, formula=name)
    if title:
        r = _title.check(clean_title(title))
        out.update(title=title, title_score=r["score"], title_issues=[f"{k}: {m}" for k, m in r["issues"]])
    return out

if __name__ == "__main__":
    a = sys.argv[1:]
    h = a[a.index("--hook") + 1] if "--hook" in a else None
    t = a[a.index("--title") + 1] if "--title" in a else None
    print(json.dumps(check(h, t), indent=1, ensure_ascii=False))
