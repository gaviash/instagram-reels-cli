import json, glob, sys, os, statistics as st
from collections import Counter
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw"))
prefix = sys.argv[1]
files = sorted(glob.glob(prefix + "_p*.json"))
files = [f for f in files if not f.endswith(".http.json")]
allp = []
for f in files:
    o = json.load(open(f, encoding="utf-8")); allp += [(f, p) for p in o["posts"]]
    print(f, "posts", len(o["posts"]), "next", bool(o["next_cursor"]))
codes = [p["code"] for _, p in allp]
print("total", len(codes), "uniques", len(set(codes)), "doublons", len(codes) - len(set(codes)))
fields = {"link": lambda p: p["link"], "id": lambda p: p["id"], "owner.username": lambda p: (p["owner"] or {}).get("username"),
          "published_at": lambda p: p["published_at"], "caption": lambda p: p["caption"],
          "play_count": lambda p: p["stats"]["play_count"], "view_count": lambda p: p["stats"]["view_count"],
          "like_count": lambda p: p["stats"]["like_count"], "comment_count": lambda p: p["stats"]["comment_count"],
          "video.duration": lambda p: (p["video"] or {}).get("duration_seconds"), "video.link": lambda p: (p["video"] or {}).get("link"),
          "audio": lambda p: p["audio"], "image": lambda p: p["image"], "type": lambda p: p["type"],
          "are_likes_hidden": lambda p: p["are_likes_hidden"]}
n = len(allp) or 1
print("taux de remplissage:", {k: f"{sum(1 for _, p in allp if fn(p) is not None)}/{len(allp)}" for k, fn in fields.items()})
dates = sorted(p["published_at"] for _, p in allp if p["published_at"])
if dates: print("dates", dates[0], "->", dates[-1], "médiane", dates[len(dates)//2])
plays = [p["stats"]["play_count"] for _, p in allp]
print("play_count dans l'ordre:", plays)
likes = [p["stats"]["like_count"] for _, p in allp]
print("like_count dans l'ordre:", likes)
first = json.load(open(files[0], encoding="utf-8"))
print("related:", [r["keyword"] for r in first["related_keywords"]])
print("description:", (first["description"] or {}).get("text", "")[:200])
for _, p in allp[:4]:
    print("-", p["link"], (p["owner"] or {}).get("username"), p["published_at"], (p["caption"] or "")[:80].replace("\n", " "))
