import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from goku import parser, policy
from goku.core import Goku


class ParserTests(unittest.TestCase):
    def test_tanglish_open_chrome(self):
        i = parser.parse("hey goku chrome open pannu")
        self.assertEqual((i.action, i.target, i.language),
                         ("open_app", "chrome", "tanglish"))

    def test_canva_thira(self):
        i = parser.parse("goku canva thira")
        self.assertEqual((i.action, i.target), ("open_site", "canva"))

    def test_downloads_folder(self):
        i = parser.parse("downloads folder open pannu")
        self.assertEqual((i.action, i.target), ("open_folder", "Downloads"))

    def test_resume_file(self):
        i = parser.parse("en resume file open pannu")
        self.assertEqual((i.action, i.query), ("open_file", "resume"))

    def test_youtube_search_tanglish(self):
        i = parser.parse("youtube la ai agents search pannu")
        self.assertEqual((i.action, i.target, i.query),
                         ("search", "youtube", "ai agents"))

    def test_create_folder_tanglish(self):
        i = parser.parse("Projects nu folder create pannu")
        self.assertEqual((i.action, i.target), ("create_folder", "projects"))

    def test_time_tanglish(self):
        self.assertEqual(parser.parse("ippo time enna").action, "time")


class PolicyTests(unittest.TestCase):
    def test_pay_blocked(self):
        i = parser.parse("hey goku indha course pay pannu")
        self.assertEqual(policy.decide(i).level, "block")

    def test_reply_blocked(self):
        i = parser.parse("whatsapp message ku reply pannu")
        self.assertEqual(policy.decide(i).level, "block")

    def test_delete_recycle_needs_permission(self):
        # v2: delete = recycle bin, only with Hari's permission
        i = parser.parse("andha file delete pannu")
        self.assertEqual(policy.decide(i).level, "confirm")

    def test_create_needs_confirm(self):
        i = parser.parse("Projects nu folder create pannu")
        self.assertEqual(policy.decide(i).level, "confirm")

    def test_open_allowed(self):
        i = parser.parse("canva open pannu")
        self.assertEqual(policy.decide(i).level, "allow")


class CoreDryRunTests(unittest.TestCase):
    def setUp(self):
        self.goku = Goku(dry_run=True)

    def test_open_canva_dry(self):
        r = self.goku.handle("hey goku canva thira")
        self.assertEqual(r.decision, "allow")
        self.assertIn("canva", r.text.lower())

    def test_blocked_never_runs(self):
        r = self.goku.handle("goku pay pannu", confirm=lambda q: True)
        self.assertEqual(r.decision, "block")

    def test_confirm_denied(self):
        r = self.goku.handle("Projects nu folder create pannu",
                             confirm=lambda q: False)
        self.assertEqual(r.decision, "confirm-denied")

    def test_confirm_approved(self):
        r = self.goku.handle("Projects nu folder create pannu",
                             confirm=lambda q: True)
        self.assertIn("Folder created", r.text)


if __name__ == "__main__":
    unittest.main()


class V2Tests(unittest.TestCase):
    def test_click_text_tanglish(self):
        i = parser.parse("Create a design click pannu")
        self.assertEqual((i.action, i.text), ("click_text", "create a design"))
        self.assertEqual(policy.decide(i).level, "confirm")

    def test_scroll_and_save(self):
        self.assertEqual(parser.parse("keezha scroll pannu").action, "scroll")
        i = parser.parse("save pannu")
        self.assertEqual((i.action, i.target), ("press_keys", "ctrl+s"))

    def test_any_app_open(self):
        i = parser.parse("photoshop open pannu")
        self.assertEqual(i.action, "open_any")

    def test_recycle_needs_permission_not_block(self):
        i = parser.parse("old notes file delete pannu")
        self.assertEqual(i.action, "recycle_file")
        self.assertEqual(policy.decide(i).level, "confirm")

    def test_permanent_delete_blocked(self):
        i = parser.parse("permanently delete pannu")
        self.assertEqual(policy.decide(i).level, "block")

    def test_multistep_plan_dry(self):
        g = Goku(dry_run=True)
        r = g.handle("canva open pannu apram create a design click pannu",
                     confirm=lambda q: True)
        self.assertEqual(r.action, "plan")
        self.assertIn("click", r.text.lower())

    def test_plan_with_blocked_step_stops(self):
        g = Goku(dry_run=True)
        r = g.handle("chrome open pannu apram pay pannu",
                     confirm=lambda q: True)
        self.assertEqual(r.decision, "block")


class V3Tests(unittest.TestCase):
    def test_full_access_no_confirmation(self):
        g = Goku(dry_run=True, full_access=True)
        r = g.handle("Projects nu folder create pannu")  # no confirm callback
        self.assertIn("Folder created", r.text)

    def test_full_access_still_blocks_pay_and_reply(self):
        g = Goku(dry_run=True, full_access=True)
        self.assertEqual(g.handle("pay pannu").decision, "block")
        self.assertEqual(
            g.handle("whatsapp message ku reply pannu").decision, "block")

    def test_server_api_dry(self):
        import json as _json
        import os
        import threading
        import urllib.request
        os.environ["GOKU_DRY_RUN"] = "1"
        from goku import server
        srv, url = server.serve(port=0)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            html = urllib.request.urlopen(
                f"http://127.0.0.1:{port}/", timeout=5).read().decode()
            self.assertIn("Hey Jarvis", html)
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/command",
                data=_json.dumps({"command": "canva thira"}).encode(),
                headers={"Content-Type": "application/json",
                         "X-Goku-Token": server.TOKEN})
            data = _json.loads(urllib.request.urlopen(req, timeout=5).read())
            self.assertIn("canva", data["text"].lower())
        finally:
            srv.shutdown()


class V4Tests(unittest.TestCase):
    def test_wake_up_and_reel_commands(self):
        self.assertEqual(parser.strip_wake("Wake up, Goku"), "")
        self.assertEqual(parser.parse("save memory").action, "save_memory")
        self.assertEqual(parser.parse("close yourself").action, "close_self")
        self.assertEqual(parser.parse("inniki calories evlo").action,
                         "calories_today")
        self.assertEqual(parser.parse("idhu enna calories evlo").action,
                         "scan_camera")

    def test_memory_calories_roundtrip(self):
        import tempfile
        from pathlib import Path as _P
        from goku import memory_store
        old = memory_store.STORE
        with tempfile.TemporaryDirectory() as td:
            memory_store.STORE = _P(td) / "memory.json"
            try:
                total = memory_store.add_calories("walnut", 78)
                self.assertEqual(total, 78)
                self.assertEqual(memory_store.today_calories()[0], 78)
            finally:
                memory_store.STORE = old


class V5Tests(unittest.TestCase):
    def test_tamil_script_commands_understood(self):
        i = parser.parse("குரோம் ஓபன் பண்ணு")
        self.assertEqual((i.action, i.target), ("open_app", "chrome"))
        i = parser.parse("கேன்வா திற")
        self.assertEqual((i.action, i.target), ("open_site", "canva"))
        i = parser.parse("இப்போ நேரம் என்ன")
        self.assertEqual(i.action, "time")
        i = parser.parse("டவுன்லோட்ஸ் ஃபோல்டர் ஓபன் பண்ணு")
        self.assertEqual((i.action, i.target), ("open_folder", "Downloads"))

    def test_replies_are_english(self):
        g = Goku(dry_run=True, full_access=True)
        r = g.handle("குரோம் ஓபன் பண்ணு")
        self.assertIn("Opened Chrome", r.text)
        r = g.handle("hey goku")
        self.assertIn("listening", r.text.lower())


class V6Tests(unittest.TestCase):
    def test_hari_exact_command_plan(self):
        g = Goku(dry_run=True, full_access=True)
        r = g.handle("open chrome and youtube and play nallaru po song")
        self.assertIn("Opened Chrome", r.text)
        self.assertIn("Playing 'nallaru po'", r.text)

    def test_play_song_parser(self):
        i = parser.parse("play nallaru po song")
        self.assertEqual((i.action, i.query), ("play_song", "nallaru po"))
        i = parser.parse("youtube")
        self.assertEqual(i.action, "open_site")


class V7Tests(unittest.TestCase):
    def test_youtube_picker_skips_shorts(self):
        from goku.tools import Tools
        cands = [
            {"id": "shorts12345", "title": "Nallaru Po #shorts", "seconds": 32},
            {"id": "fullsong123", "title": "Nallaru Po Official Video Song",
             "seconds": 245},
            {"id": "wrongvideo1", "title": "Some Other Song", "seconds": 200},
        ]
        pick = Tools._pick_youtube("nallaru po", cands)
        self.assertEqual(pick["id"], "fullsong123")


class V8Tests(unittest.TestCase):
    def test_instagram_not_system(self):
        i = parser.parse("open Instagram in Chrome")
        self.assertEqual((i.action, i.target), ("open_site", "instagram"))

    def test_whatsapp_and_canva_presentation(self):
        self.assertEqual(parser.parse("web whatsapp login pannu").target,
                         "whatsapp")
        self.assertEqual(
            parser.parse("canva open panni presentation kulla po").target,
            "canva_presentation")

    def test_hey_jarvis_wake(self):
        self.assertEqual(parser.strip_wake("Hey Jarvis, open chrome"),
                         "open chrome")


class V9Tests(unittest.TestCase):
    def test_settings_wifi_deep_link(self):
        i = parser.parse("go to Wi-Fi settings")
        self.assertEqual(i.query, "ms-settings:network-wifi")

    def test_comment_prompt_is_command_prompt(self):
        i = parser.parse("open comment prompt")
        self.assertEqual((i.action, i.target), ("open_app", "cmd"))

    def test_trailer_picker_prefers_trailer(self):
        from goku.tools import Tools
        cands = [
            {"id": "songvideo12", "title": "Doomsday Official Song",
             "seconds": 240},
            {"id": "trailer1234", "title": "Doomsday Official Trailer",
             "seconds": 150},
        ]
        pick = Tools._pick_youtube("doomsday trailer", cands)
        self.assertEqual(pick["id"], "trailer1234")


class V10Tests(unittest.TestCase):
    def test_app_aliases(self):
        self.assertEqual(parser.parse("open anti gravity").target,
                         "antigravity")
        self.assertEqual(parser.parse("open nvidia app").target, "nvidia")
        self.assertEqual(parser.parse("open file explorer").target,
                         "explorer")
        self.assertEqual(parser.parse("open powershell").target,
                         "powershell")


class V11Tests(unittest.TestCase):
    def test_close_and_inside_and_social(self):
        g = Goku(dry_run=True, full_access=True)
        self.assertIn("Closed youtube", g.handle("close YouTube").text)
        self.assertIn("student management",
                      g.handle("open image inside student management folder").text)
        self.assertIn("profile hari",
                      g.handle("instagram la hari search pannu").text)
        self.assertIn("WhatsApp",
                      g.handle("whatsapp la amma message: naan varen").text)


class V12Tests(unittest.TestCase):
    def test_gemini_site_and_under_folder(self):
        g = Goku(dry_run=True, full_access=True)
        self.assertIn("gemini", g.handle("open Gemini in Chrome").text)
        self.assertIn("student management", g.handle(
            "open image file under the student management folder").text)
        self.assertEqual(parser.parse("open cyberton folder").action,
                         "open_folder")


class V13Tests(unittest.TestCase):
    def test_pronunciation_correction(self):
        g = Goku(dry_run=True, full_access=True)
        self.assertIn("claude", g.handle("open cloud").text)
        self.assertIn("vercel", g.handle("open mersal").text)
        self.assertIn("github", g.handle("open get her").text)
        self.assertIn("prakash ece", g.handle(
            "open whatsapp and send hi to prakash ece").text)


class V14Tests(unittest.TestCase):
    def test_hf_hook_no_key_no_call(self):
        import os
        from goku.llm import ask_huggingface
        old = os.environ.pop("HF_API_KEY", None)
        try:
            self.assertIsNone(ask_huggingface("hi"))
        finally:
            if old:
                os.environ["HF_API_KEY"] = old
