"""Sonde réelle : appelle les fonctions upstream, compte les requêtes HTTP,
garde les réponses brutes Instagram et les sorties parsées dans raw/."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "raw"), exist_ok=True)
sys.path.insert(0, os.path.join(HERE, "..", "upstream"))
from curl_cffi import requests as cr
from instagram import discovery, posts, refs

LOG = []
_orig = cr.Session.request
def _req(self, method, url, *a, **k):
    t = time.time()
    r = _orig(self, method, url, *a, **k)
    LOG.append({"method": method, "url": url.split("?")[0], "status": r.status_code,
                "bytes": len(r.content or b""), "s": round(time.time() - t, 2), "text": r.text})
    return r
cr.Session.request = _req

def run(name, fn):
    LOG.clear(); t = time.time(); err = None; out = None
    try:
        out = fn()
    except Exception as e:
        err = f"{type(e).__name__}: {e}"
    dt = round(time.time() - t, 2)
    json.dump(out, open(os.path.join(HERE, "raw", name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump([{k: v for k, v in l.items() if k != "text"} | {"body": l["text"]} for l in LOG],
              open(os.path.join(HERE, "raw", name + ".http.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(json.dumps({"test": name, "s": dt, "requests": len(LOG), "statuses": [l["status"] for l in LOG],
                      "error": err}), flush=True)
    return out

if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "search":           # search <kw> <pages>
        kw, pages = args[0], int(args[1]); cur = None
        for p in range(pages):
            o = run(f"search_{kw.replace(' ', '_')}_p{p+1}", lambda: discovery.search_keyword(kw, cursor=cur))
            if not o or not o.get("next_cursor"): break
            cur = o["next_cursor"]; time.sleep(2)
    elif cmd == "hashtag":
        tag, pages = refs.resolve_tag(args[0]), int(args[1]); cur = None
        for p in range(pages):
            o = run(f"hashtag_{tag}_p{p+1}", lambda: discovery.hashtag_posts(tag, cursor=cur))
            if not o or not o.get("next_cursor"): break
            cur = o["next_cursor"]; time.sleep(2)
    elif cmd == "trending":
        run("trending", discovery.explore_trending)
    elif cmd == "details":
        run(f"details_{args[0]}", lambda: posts.get_details(refs.resolve_post(args[0])))
    elif cmd == "media":
        run(f"media_{args[0]}", lambda: posts.get_media(refs.resolve_post(args[0])))
    elif cmd == "audio":
        run(f"audio_{args[0]}", lambda: discovery.audio_details(refs.resolve_audio(args[0])))
