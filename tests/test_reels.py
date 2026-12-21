"""Tests hors ligne de reels.py (aucune requête réseau) :  .venv/bin/python -I tests/test_reels.py"""
import base64
import contextlib
import io
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import reels  # noqa: E402

FIX = os.path.join(ROOT, "upstream", "instagram", "fixtures")
YTDLP_JSON = {"id": "DgIfuC8x6Ml", "channel": "regulatedwithjulia", "timestamp": 1795541606, "like_count": 3,
              "comment_count": 6, "description": "The days of glamorising burnout are over.",
              "formats": [{"url": "https://cdn/x"}], "comments": [
                  {"author": "a", "text": "low", "like_count": 1}, {"author": "b", "text": "top", "like_count": 9}]}


def fake_ytdlp(returncode=0, stdout=None, stderr=""):
    """Remplace yt-dlp : which() le trouve, subprocess.run renvoie ce JSON."""
    return (mock.patch.object(reels.shutil, "which", side_effect=lambda n: "/bin/yt-dlp" if n == "yt-dlp" else None),
            mock.patch.object(reels.subprocess, "run", return_value=mock.Mock(
                returncode=returncode, stdout=json.dumps(YTDLP_JSON) if stdout is None else stdout, stderr=stderr)))


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = reels.main(argv)
    return code, out.getvalue(), err.getvalue()


def post(code, plays=None, likes=None):
    return {"code": code, "id": "4017489013283287949", "link": f"https://www.instagram.com/reel/{code}/",
            "caption": "x" * 300, "published_at": None, "owner": {"username": "u"},
            "stats": {"play_count": plays, "like_count": likes, "comment_count": None}, "video": None}


class Derived(unittest.TestCase):
    def test_est_date_from_id(self):  # vérifié en réel : taken_at 2026-10-27T23:00:07Z
        self.assertEqual(reels.est_date("4017489013283287949"), "2026-10-27")
        self.assertIsNone(reels.est_date("abc"))

    def test_cdn_duration(self):
        efg = base64.urlsafe_b64encode(json.dumps({"duration_s": 99}).encode()).decode().rstrip("=")
        self.assertEqual(reels.cdn_duration(f"https://x.fbcdn.net/v.mp4?efg={efg}&oe=1"), 99)
        self.assertIsNone(reels.cdn_duration("https://x.fbcdn.net/v.mp4"))
        self.assertIsNone(reels.cdn_duration(None))

    def test_manifest_duration(self):
        self.assertEqual(reels.manifest_duration({"video_dash_manifest": '<MPD mediaPresentationDuration="PT99.472832S">'}), 99.473)
        self.assertIsNone(reels.manifest_duration({}))


class Validation(unittest.TestCase):
    def test_keyword_lowercased(self):  # Instagram renvoie 0 résultat pour "AI productivity"
        self.assertEqual(reels.keyword("  AI   Productivity "), "ai productivity")
        for bad in ("", "   ", "x" * 101):
            with self.assertRaises(reels.Fail):
                reels.keyword(bad)

    def test_post_ref(self):
        self.assertEqual(reels.post_ref("https://www.instagram.com/reel/DfA_PjVyPON/")[0], "DfA_PjVyPON")
        self.assertEqual(reels.post_ref("DfA_PjVyPON")[0], "DfA_PjVyPON")
        for bad in ("https://evil.example.com/reel/DfA_PjVyPON/", "https://www.instagram.com/share/reel/_abc/x",
                    "https://www.instagram.com/reel/DfA;rm -rf ~/", "$(id)", "https://www.instagram.com/nike/"):
            with self.assertRaises(reels.Fail, msg=bad):
                reels.post_ref(bad)


class Output(unittest.TestCase):
    def test_pack_keeps_null_never_zero(self):
        rows, unavailable = reels.pack([post("AAAAA1", plays=5), post("AAAAA2", plays=None)], 50)
        self.assertEqual(unavailable, ["published_at", "like_count", "comment_count"])
        self.assertNotIn("like_count", rows[0])
        self.assertIsNone(rows[1]["play_count"])            # absent partiel : reste null
        self.assertEqual(rows[0]["published_est"], "2026-10-27")
        self.assertLessEqual(len(rows[0]["caption"]), 50)

    def test_text_mode_strips_terminal_escapes(self):
        evil = post("AAAAA1", plays=1)
        evil["caption"] = "hi\x1b]0;pwned\x07\x1b[2J there\nnext"
        with mock.patch.object(reels.discovery, "search_keyword", return_value={"posts": [evil], "next_cursor": None}):
            code, out, _ = run(["search", "x"])
        self.assertNotIn("\x1b", out)
        self.assertIn("hi]0;pwned[2J there next", out)

    def test_collect_dedup_and_stop(self):
        pages = {None: {"posts": [post("AAAAA1"), post("AAAAA2")], "next_cursor": "c1"},
                 "c1": {"posts": [post("AAAAA2"), post("AAAAA3")], "next_cursor": None}}
        calls = []
        items, _, meta = reels.collect(lambda c: calls.append(c) or pages[c], "posts", 10, 8, 0)
        self.assertEqual([p["code"] for p in items], ["AAAAA1", "AAAAA2", "AAAAA3"])
        self.assertEqual(meta, {"pages": 2, "received": 4, "duplicates": 1, "filtered": 0, "has_more": False, "error": None})
        items, _, meta = reels.collect(lambda c: pages[c], "posts", 10, 1, 0)
        self.assertEqual(meta["pages"], 1)                   # --max-pages respecté
        items, _, meta = reels.collect(lambda c: pages[c], "posts", 1, 8, 0)
        self.assertEqual((len(items), meta["pages"]), (2, 1))  # --limit atteint : pas de page de plus, page gardée entière


class Commands(unittest.TestCase):
    def test_search_offline_through_upstream_parser(self):
        seen = {}

        def graphql(name, **kw):
            seen.update(kw)
            return fixture("popular_travel.json")
        with mock.patch.object(reels.discovery, "graphql", graphql):
            code, out, _ = run(["search", "Travel", "--json", "--limit", "2", "--max-pages", "1", "--caption-len", "40"])
        self.assertEqual(code, 0)
        self.assertEqual(seen["keyword"], "travel")
        data = json.loads(out)
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["results"][0]["play_count"], 30178854)
        self.assertIn("like_count", data["unavailable"])
        self.assertTrue(all(len(r["caption"]) <= 40 for r in data["results"]))
        self.assertTrue(data["related"])

    def test_urls_format(self):
        with mock.patch.object(reels.discovery, "graphql", lambda name, **kw: fixture("popular_travel.json")):
            code, out, _ = run(["search", "travel", "--urls", "--limit", "3", "--max-pages", "1"])
        self.assertEqual(out.split(), [f"https://www.instagram.com/reel/{c}/" for c in ("DTfS7SMEk8B", "DSI7LxnEbrb", "DW14TyKjKya")])

    def test_details_offline(self):
        asked = {}

        def graphql(name, **kw):
            asked[name] = kw
            return fixture("post_loggedout_carousel.json")
        with mock.patch.object(reels.posts, "graphql", graphql):
            code, out, _ = run(["details", "https://www.instagram.com/p/DdEo7DPG8x2/", "--json"])
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(list(asked), ["PolarisLoggedOutDesktopWWWPostRootContentQuery"])  # 1 seule requête
        self.assertEqual((data["like_count"], data["comment_count"]), (343210, 7377))

    def test_exit_codes(self):
        f = reels.fetch
        for exc, expected in ((f.InstagramBlocked("429"), 5), (f.InstagramGated("login"), 5),
                              (f.InstagramUpstreamError("5xx"), 6), (f.InstagramNotFound("x"), 4)):
            with mock.patch.object(reels.discovery, "search_keyword", side_effect=exc):
                code, out, err = run(["search", "x"])
            self.assertEqual(code, expected)
            self.assertEqual(out, "")
            self.assertEqual(json.loads(err)["exit"], expected)
        with mock.patch.object(reels.discovery, "search_keyword", return_value={"posts": [], "next_cursor": None}):
            self.assertEqual(run(["search", "x"])[0], 3)

    def test_download_argv_is_safe(self):
        with mock.patch.object(reels.shutil, "which", side_effect=lambda n: "/bin/" + n if n == "yt-dlp" else None), \
                mock.patch.object(reels.subprocess, "run") as sp, mock.patch.object(reels.os, "makedirs"), \
                mock.patch.object(reels.os.path, "isfile", return_value=True), \
                mock.patch.object(reels.os.path, "getsize", return_value=10):
            sp.return_value = mock.Mock(returncode=0, stdout="/tmp/x/DfA_PjVyPON.mp4\n", stderr="")
            code, out, _ = run(["download", "https://www.instagram.com/reels/DfA_PjVyPON/?igsh=zz", "--out", "/tmp/x"])
        argv = sp.call_args.args[0]
        self.assertEqual(code, 0)
        self.assertNotIn("shell", sp.call_args.kwargs)
        for flag in ("--no-config", "--no-plugin-dirs", "--no-cookies", "--encoding", "--"):
            self.assertIn(flag, argv)
        self.assertEqual(argv[-2:], ["--", "https://www.instagram.com/reel/DfA_PjVyPON/"])  # URL reconstruite
        self.assertEqual(out.strip(), "/tmp/x/DfA_PjVyPON.mp4")


class YtDlp(unittest.TestCase):
    def test_meta_compact_and_safe_argv(self):
        which, run_ = fake_ytdlp()
        with which, run_ as sp:
            code, out, _ = run(["meta", "https://www.instagram.com/reel/DgIfuC8x6Ml/?igsh=x", "--comments", "1", "--json"])
        data = json.loads(out)
        self.assertEqual(code, 0)
        r = data["results"][0]
        self.assertEqual((r["published_at"], r["like_count"], r["comment_count"]), ("2026-11-24T17:33:26Z", 3, 6))
        self.assertEqual(data["unavailable"], ["play_count"])           # yt-dlp ne donne pas les vues
        self.assertEqual(r["top_comments"][0]["text"], "low")  # ordre d'Instagram
        argv = sp.call_args.args[0]
        self.assertIn("--no-config", argv)
        self.assertIn("--skip-download", argv)
        self.assertEqual(argv[-2:], ["--", "https://www.instagram.com/reel/DgIfuC8x6Ml/"])

    def test_meta_full_drops_heavy_keys(self):
        which, run_ = fake_ytdlp()
        with which, run_:
            _, out, _ = run(["meta", "DgIfuC8x6Ml", "--full"])
        res = json.loads(out)["results"][0]
        self.assertNotIn("formats", res)
        self.assertEqual(res["like_count"], 3)

    def test_meta_reads_stdin_and_validates_all_first(self):
        which, run_ = fake_ytdlp()
        with which, run_ as sp, mock.patch.object(sys, "stdin", io.StringIO("DgIfuC8x6Ml\nhttps://evil.com/reel/x/\n")):
            code, _, err = run(["meta", "-"])
        self.assertEqual(code, 2)
        sp.assert_not_called()                                           # aucune requête si une URL est invalide

    def test_ytdlp_error_classes(self):
        self.assertEqual(reels.ytdlp_error("ERROR: rate-limit reached or login required").code, 5)
        self.assertEqual(reels.ytdlp_error("HTTP Error 404").code, 4)
        self.assertEqual(reels.ytdlp_error("boom").code, 7)

    def test_search_enrich_ytdlp_keeps_plays(self):
        page = {"posts": [post("DgIfuC8x6Ml", plays=3387)], "next_cursor": None, "related_keywords": []}
        which, run_ = fake_ytdlp()
        with which, run_, mock.patch.object(reels.discovery, "search_keyword", return_value=page):
            code, out, _ = run(["search", "x", "--enrich", "ytdlp", "--json"])
        data = json.loads(out)
        r = data["results"][0]
        self.assertEqual((code, data["enriched"], data["unavailable"]), (0, "1/1", []))
        self.assertEqual((r["play_count"], r["like_count"], r["published_at"]), (3387, 3, "2026-11-24T17:33:26Z"))

    def test_enrich_stops_on_block(self):
        page = {"posts": [post("AAAAA1"), post("AAAAA2")], "next_cursor": None}
        which, run_ = fake_ytdlp(returncode=1, stderr="ERROR: rate-limit reached or login required")
        with which, run_ as sp, mock.patch.object(reels.discovery, "search_keyword", return_value=page):
            code, out, err = run(["search", "x", "--enrich", "ytdlp", "--json", "--delay", "0"])
        self.assertEqual(code, 5)
        self.assertEqual(sp.call_count, 1)                               # arrêt dès le premier refus
        self.assertEqual(json.loads(out)["enriched"], "0/2")             # données partielles quand même

    def test_enrich_limit(self):
        self.assertEqual(run(["search", "x", "--enrich", "ytdlp", "--limit", "31"])[0], 2)


class Help(unittest.TestCase):
    def test_help_topics(self):
        code, out, _ = run(["help"])
        self.assertEqual(code, 0)
        self.assertIn("CODES", out)
        code, out, _ = run(["help", "search"])
        self.assertIn("--enrich", out)
        code, out, _ = run(["help", "guide"])
        self.assertIn("yt-dlp", out)
        self.assertEqual(run(["help", "nope"])[0], 2)

    def test_doctor_offline(self):
        code, out, _ = run(["doctor"])
        self.assertEqual(code, 0, out)
        from instagram.queries import QUERIES  # pas d'identifiant codé en dur : suit le commit épinglé
        self.assertIn(QUERIES["PolarisLoggedOutPopularSearchPageQuery"]["doc_id"], out)


class ReviewFixes(unittest.TestCase):
    """Un test par point retenu de la revue Codex (docs/REVIEW_CODEX.md)."""

    def test_sort_happens_before_limit(self):
        page = {"posts": [post(f"AAAAA{i}", plays=i) for i in range(1, 6)], "next_cursor": None}
        with mock.patch.object(reels.discovery, "search_keyword", return_value=page):
            _, out, _ = run(["search", "x", "--limit", "2", "--sort", "plays", "--urls"])
        self.assertEqual(out.split(), ["https://www.instagram.com/reel/AAAAA5/", "https://www.instagram.com/reel/AAAAA4/"])

    def test_sort_plays_zero_before_unknown(self):
        items = reels.sort_items([post("AAAAA1", plays=None), post("AAAAA2", plays=0), post("AAAAA3", plays=7)], "plays")
        self.assertEqual([p["code"] for p in items], ["AAAAA3", "AAAAA2", "AAAAA1"])

    def test_max_age_uses_exact_time(self):
        p = post("AAAAA1")
        p["published_at"] = reels.iso(reels.time.time() - 20 * 3600)  # il y a 20 h
        self.assertTrue(reels.max_age_filter(1)(p))
        p["published_at"] = reels.iso(reels.time.time() - 26 * 3600)
        self.assertFalse(reels.max_age_filter(1)(p))

    def test_partial_results_kept_when_page_2_is_refused(self):
        calls = []

        def fn(q, cursor=None):
            calls.append(cursor)
            if cursor:
                raise reels.fetch.InstagramBlocked("HTTP 429")
            return {"posts": [post("AAAAA1", plays=1)], "next_cursor": "c1"}
        with mock.patch.object(reels.discovery, "search_keyword", fn):
            code, out, err = run(["search", "x", "--json", "--delay", "0"])
        self.assertEqual(code, 5)
        self.assertEqual(json.loads(out)["count"], 1)                    # page 1 livrée
        self.assertEqual(len(calls), 2)                                  # aucune relance

    def test_no_retry_on_block_even_for_doctor(self):
        sent = []

        def once(*a, **k):
            sent.append(1)
            raise reels.fetch.InstagramBlocked("HTTP 429")
        with mock.patch.object(reels.discovery, "graphql",
                               lambda *a, **k: reels.fetch._retrying(once, no_retry=())):
            code, out, _ = run(["doctor", "--online"])
        self.assertEqual((code, len(sent)), (5, 1))

    def test_audio_metadata_refusal_is_not_swallowed(self):
        with mock.patch.object(reels.discovery, "_audio_page", return_value=({}, [post("AAAAA1")], "c", True)), \
                mock.patch.object(reels.discovery, "_audio_page_meta", side_effect=reels.fetch.InstagramBlocked("403")), \
                mock.patch.object(reels.discovery, "audio_reels") as more:
            code, _, _ = run(["audio", "123", "--delay", "0"])
        self.assertEqual(code, 5)
        more.assert_not_called()

    def test_ytdlp_error_reads_whole_message(self):
        long = "x" * 500 + " ERROR: [Instagram] abc: HTTP Error 403: Forbidden"
        self.assertEqual(reels.ytdlp_error(long).code, 5)
        self.assertEqual(reels.ytdlp_error("ERROR: id 1429 unsupported").code, 7)  # « 429 » dans un id

    def test_text_cells_stay_on_one_line(self):
        page = {"posts": [post("AAAAA1", plays=1)], "next_cursor": None,
                "related_keywords": [{"keyword": "a\nb\tc"}]}
        with mock.patch.object(reels.discovery, "search_keyword", return_value=page):
            _, out, _ = run(["search", "x"])
        self.assertIn("# related: a b c", out)

    def test_invalid_numbers_rejected_before_any_request(self):
        with mock.patch.object(reels.discovery, "search_keyword") as sk:
            for argv in (["--limit", "97"], ["--delay", "nan"], ["--max-age", "-1"]):
                self.assertEqual(run(["search", "x", *argv])[0], 2, argv)
        sk.assert_not_called()

    def test_comments_needs_ytdlp_enrich(self):
        self.assertEqual(run(["search", "x", "--comments", "2"])[0], 2)

    def test_shortcode_from_instagram_is_validated(self):
        with self.assertRaises(reels.Fail):
            reels.canonical("--exec=x")


class Windows(unittest.TestCase):
    def test_emoji_caption_survives_a_cp1252_pipe(self):
        raw = io.BytesIO()
        cp1252 = io.TextIOWrapper(raw, encoding="cp1252")
        evil = post("AAAAA1", plays=1)
        evil["caption"] = "cookies 🍪 ❤️‍🔥"
        with mock.patch.object(reels.discovery, "search_keyword", return_value={"posts": [evil], "next_cursor": None}), \
                mock.patch.object(sys, "stdout", cp1252), contextlib.redirect_stderr(io.StringIO()):
            code = reels.main(["search", "x"])
            sys.stdout.flush()
        self.assertEqual(code, 0)
        self.assertIn("cookies 🍪", raw.getvalue().decode("utf-8"))


    def test_powershell_scripts_survive_windows_powershell_5(self):
        for name in ("install.ps1", "reels.ps1"):
            data = open(os.path.join(ROOT, name), "rb").read()
            self.assertTrue(data.startswith(b"\xef\xbb\xbf"), f"{name} : BOM UTF-8 requis (sinon lu en cp1252)")
            text = data.decode("utf-8-sig")
            self.assertNotIn("\n", text.replace("\r\n", ""), f"{name} : fins de ligne CRLF")
            for quote in "\u2018\u2019\u201c\u201d\u2014":   # devenus guillemets PowerShell en cp1252
                self.assertNotIn(quote, text, f"{name} contient {quote!r}")
        self.assertNotIn(".cmd", [os.path.splitext(f)[1] for f in os.listdir(ROOT)])  # cmd.exe réinterpréterait & | %


if __name__ == "__main__":
    unittest.main()
