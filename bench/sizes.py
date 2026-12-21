"""Tailles des sorties pour 10/20/50/96 résultats, sur les mêmes pages capturées ('ai tools', 8 pages)."""
import contextlib, io, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import reels
from unittest import mock
RAW = os.path.join(HERE, "raw")
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
pages = [json.load(open(f"{RAW}/search_ai_tools_p{i}.json", encoding="utf-8")) for i in range(1, 9)]
bodies = [json.load(open(f"{RAW}/search_ai_tools_p{i}.http.json", encoding="utf-8"))[0]["body"] for i in range(1, 9)]
by_cursor = {None: pages[0], **{pages[i]["next_cursor"]: pages[i + 1] for i in range(7)}}
for n in (10, 20, 50, 96):
    k = -(-n // 12)
    files = {"1_instagram_brut": "".join(bodies[:k]),
             "2_omkar_api": "".join(json.dumps(p, ensure_ascii=False) for p in pages[:k])}
    for fmt in ("full", "text", "json", "urls"):
        out = io.StringIO()
        with mock.patch.object(reels.discovery, "search_keyword", lambda q, cursor=None: by_cursor[cursor]), \
                contextlib.redirect_stdout(out):
            argv = ["search", "ai tools", "--limit", str(n), "--delay", "0"] + ([] if fmt == "text" else ["--" + fmt])
            assert reels.main(argv) == 0
        files[{"full": "3_cli_full", "text": "4_cli_texte", "json": "5_cli_json", "urls": "6_cli_urls"}[fmt]] = out.getvalue()
    for name, text in files.items():
        open(f"{HERE}/out/{n:02d}_{name}.txt", "w", encoding="utf-8").write(text)
print("ok")
