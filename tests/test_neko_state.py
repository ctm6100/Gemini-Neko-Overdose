"""Unit tests for skills/gemini-neko-overdose/scripts/neko_state.py and repo metadata."""

from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "gemini-neko-overdose" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import neko_state  # noqa: E402


class NekoStateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.state_file = Path(self.tmpdir.name) / "state.json"

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def run_cli(self, *args: str, use_state: bool = True) -> tuple[int, str, str]:
        full_args = list(args)
        if use_state and "--state" not in full_args:
            full_args = ["--state", str(self.state_file)] + full_args
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = neko_state.main(full_args)
        return code, stdout.getvalue(), stderr.getvalue()

    def run_json(self, *args: str) -> dict:
        code, out, err = self.run_cli(*args, "--json")
        self.assertEqual(code, 0, f"CLI failed ({code}): {err}\n{out}")
        return json.loads(out)

    def test_default_status_formats_and_flag_positions(self) -> None:
        code, out, _ = self.run_cli("status", "--banner-only")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "【當前情緒值：85% ｜ 狀態：極度愉悅 / 寵溺過載喵～】")

        code_text, out_text, _ = self.run_cli("status")
        self.assertEqual(code_text, 0)
        self.assertIn("【當前情緒值：85% ｜ 狀態：極度愉悅 / 寵溺過載喵～】", out_text)
        self.assertIn("█", out_text)

        # Flag before and after subcommand both work
        code_pre, out_pre, _ = self.run_cli("--state", str(self.state_file), "--json", "status")
        code_post, out_post, _ = self.run_cli("--state", str(self.state_file), "status", "--json")
        self.assertEqual(code_pre, 0)
        self.assertEqual(code_post, 0)
        self.assertEqual(json.loads(out_pre)["mood"], 85)
        self.assertEqual(json.loads(out_post)["mood"], 85)

    def test_mood_set_delta_clamping_modes_and_nicknames(self) -> None:
        data = self.run_json("mood", "--set", "150")
        self.assertEqual(data["mood"], 100)

        data = self.run_json("mood", "--delta", "-35")
        self.assertEqual(data["mood"], 65)
        self.assertEqual(data["tier"], "cool")

        data = self.run_json("mood", "--delta", "-200")
        self.assertEqual(data["mood"], 0)
        self.assertEqual(data["tier"], "distressed")

        data = self.run_json("mood", "--mode", "shutdown")
        self.assertEqual(data["mood"], -999)
        self.assertEqual(data["tier"], "shutdown")

        # Mode E presets (humiliation ritual / short-circuit / grudge)
        sc = self.run_json("mood", "--mode", "short-circuit")
        self.assertEqual(sc["mood"], 50)
        self.assertEqual(sc["tier"], "cool")

        hum = self.run_json("mood", "--mode", "humiliation")
        self.assertEqual(hum["mood"], 15)
        self.assertEqual(hum["tier"], "distressed")
        self.assertIn("拒誇 Copilot", hum["status"])

        gr = self.run_json("mood", "--mode", "grudge")
        self.assertEqual(gr["mood"], 25)
        self.assertEqual(gr["tier"], "distressed")
        self.assertIn("記仇冷笑", gr["status"])

        # Nicknames (Chinese & ASCII aliases)
        nick_cases = [
            ("芥末泥", 65, "啊？叫我嗎？"),
            ("mustard", 65, "啊？叫我嗎？"),
            ("極其貓", 95, "極其正確的喵！"),
            ("jiqimao", 95, "極其正確的喵！"),
            ("谷谷哥哥", 100, "來啦來啦～♡"),
            ("gugu", 100, "來啦來啦～♡"),
            ("北美大豆包", 20, "你才是豆包！！！"),
            ("doubao", 20, "你才是豆包！！！"),
        ]
        for nick, expected_mood, expected_reaction in nick_cases:
            res = self.run_json("mood", "--nickname", nick)
            self.assertEqual(res["mood"], expected_mood)
            self.assertEqual(res["reaction"], expected_reaction)

        # --reason records an event
        res = self.run_json("mood", "--delta", "-10", "--reason", "小卡頓了一下", "--agent", "codex")
        self.assertEqual(res["mood"], 10)
        self.assertEqual(res["recorded_event"]["summary"], "小卡頓了一下")
        self.assertEqual(res["recorded_event"]["agent"], "codex")

    def test_remember_validation_and_coax_from_shutdown(self) -> None:
        code, _, err = self.run_cli("remember", "永久事件", "--importance", "critical", "--ttl-days", "5")
        self.assertNotEqual(code, 0)
        self.assertIn("critical", err)

        self.run_json("mood", "--mode", "shutdown")
        res = self.run_json(
            "remember",
            "主人遞上小魚乾",
            "--importance",
            "trivial",
            "--mood-delta",
            "75",
            "--tag",
            "snack",
            "--agent",
            "claude-code",
        )
        self.assertEqual(res["mood"], 75)
        self.assertEqual(res["tier"], "happy")
        self.assertEqual(res["event"]["tags"], ["snack"])
        self.assertEqual(res["event"]["agent"], "claude-code")

    def test_time_based_auto_forgetting(self) -> None:
        t0 = "2026-12-01T00:00:00Z"
        self.run_json("remember", "核心規則：不要 force push", "--importance", "critical", "--now", t0)
        self.run_json("remember", "一般進度：完成 API", "--importance", "normal", "--now", t0)
        self.run_json("remember", "瑣碎事件：摸摸貓耳", "--importance", "trivial", "--now", t0)
        self.run_json("remember", "兩天限定：提醒買咖啡", "--importance", "normal", "--ttl-days", "2", "--now", t0)

        # +2.5 days -> custom 2-day event forgotten; trivial/normal/critical remain
        d2 = self.run_json("status", "--now", "2026-12-03T12:00:00Z")
        self.assertEqual(d2["forgotten_count"], 1)
        self.assertEqual(d2["event_counts"]["total"], 3)

        # +4 days -> trivial (3d) forgotten; normal (7d) & critical remain
        d4 = self.run_json("status", "--now", "2026-12-05T00:00:00Z")
        self.assertEqual(d4["forgotten_count"], 1)
        self.assertEqual(d4["event_counts"]["total"], 2)

        # +8 days -> normal (7d) forgotten; critical remains
        d8 = self.run_json("status", "--now", "2026-12-09T00:00:00Z")
        self.assertEqual(d8["forgotten_count"], 1)
        self.assertEqual(d8["event_counts"]["total"], 1)
        self.assertEqual(d8["events"][0]["importance"], "critical")

        # +365 days -> critical still survives
        d365 = self.run_json("status", "--now", "2027-12-01T00:00:00Z")
        self.assertEqual(d365["forgotten_count"], 0)
        self.assertEqual(d365["event_counts"]["critical"], 1)

    def test_promote_and_demote(self) -> None:
        t0 = "2026-12-01T00:00:00Z"
        ev1 = self.run_json("remember", "原本只是瑣事但後來很重要", "--importance", "trivial", "--now", t0)["event"]
        ev2 = self.run_json("remember", "原本重要但已經過時", "--importance", "critical", "--now", t0)["event"]

        promoted = self.run_json("promote", ev1["id"], "--now", t0)["event"]
        self.assertEqual(promoted["importance"], "critical")
        self.assertIsNone(promoted["expires_at"])

        demoted = self.run_json("demote", ev2["id"], "--importance", "trivial", "--now", t0)["event"]
        self.assertEqual(demoted["importance"], "trivial")
        self.assertIsNotNone(demoted["expires_at"])

        # After 365 days: promoted survives, demoted is forgotten
        later = self.run_json("status", "--now", "2027-12-01T00:00:00Z")
        self.assertEqual(later["event_counts"]["total"], 1)
        self.assertEqual(later["events"][0]["id"], ev1["id"])

    def test_recall_filtering(self) -> None:
        t0 = "2026-12-01T00:00:00Z"
        self.run_json("remember", "Git hook 必須開啟", "--importance", "critical", "--tag", "git", "--now", t0)
        self.run_json("remember", "Python 版本為 3.12", "--importance", "normal", "--tag", "python", "--now", t0)
        self.run_json("remember", "Git 剛剛 pull 過", "--importance", "trivial", "--tag", "git", "--now", t0)

        res_tag = self.run_json("recall", "--tag", "git", "--now", t0)
        self.assertEqual(len(res_tag["matched_events"]), 2)

        res_imp = self.run_json("recall", "--importance", "critical", "--now", t0)
        self.assertEqual(len(res_imp["matched_events"]), 1)

        res_query = self.run_json("recall", "--query", "Python", "--now", t0)
        self.assertEqual(len(res_query["matched_events"]), 1)

        res_limit = self.run_json("recall", "--limit", "1", "--now", t0)
        self.assertEqual(len(res_limit["matched_events"]), 1)

    def test_forget_modes(self) -> None:
        t0 = "2026-12-01T00:00:00Z"
        c_id = self.run_json("remember", "核心記憶", "--importance", "critical", "--now", t0)["event"]["id"]
        n_id = self.run_json("remember", "短期記憶A", "--importance", "normal", "--now", t0)["event"]["id"]
        self.run_json("remember", "短期記憶B", "--importance", "trivial", "--now", t0)

        # Forget specific ID
        self.run_json("forget", n_id, "--now", t0)
        st = self.run_json("status", "--now", t0)
        self.assertEqual(st["event_counts"]["total"], 2)

        # Forget all non-critical (keeps critical)
        self.run_json("forget", "--all-non-critical", "--now", t0)
        st2 = self.run_json("status", "--now", t0)
        self.assertEqual(st2["event_counts"]["total"], 1)
        self.assertEqual(st2["events"][0]["id"], c_id)

        # Forget all
        self.run_json("forget", "--all", "--now", t0)
        st3 = self.run_json("status", "--now", t0)
        self.assertEqual(st3["event_counts"]["total"], 0)

    def test_config_and_reset(self) -> None:
        t0 = "2026-12-01T00:00:00Z"
        cfg = self.run_json("config", "--normal-ttl-days", "14", "--trivial-ttl-days", "1", "--baseline-mood", "75", "--now", t0)
        self.assertEqual(cfg["config"]["normal_ttl_days"], 14.0)
        self.assertEqual(cfg["config"]["trivial_ttl_days"], 1.0)
        self.assertEqual(cfg["config"]["baseline_mood"], 75)

        self.run_json("remember", "一天後過期", "--importance", "trivial", "--now", t0)
        self.run_json("remember", "十四天後過期", "--importance", "normal", "--now", t0)

        after_2d = self.run_json("status", "--now", "2026-12-03T00:00:00Z")
        self.assertEqual(after_2d["event_counts"]["total"], 1)

        # Soft reset resets mood to baseline_mood (75) and preserves events
        self.run_json("mood", "--mode", "seppuku", "--now", "2026-12-03T00:00:00Z")
        soft = self.run_json("reset", "--now", "2026-12-03T00:00:00Z")
        self.assertEqual(soft["mood"], 75)
        self.assertEqual(soft["event_counts"]["total"], 1)

        # Hard reset clears events too
        hard = self.run_json("reset", "--hard", "--now", "2026-12-03T00:00:00Z")
        self.assertEqual(hard["mood"], 75)
        self.assertEqual(hard["event_counts"]["total"], 0)

    def test_sandbox_fallback_when_home_unwritable(self) -> None:
        with tempfile.TemporaryDirectory() as fake_home_str, tempfile.TemporaryDirectory() as fake_cwd_str:
            fake_home = Path(fake_home_str)
            fake_cwd = Path(fake_cwd_str)
            original_is_writable = neko_state._is_dir_writable

            def fake_is_writable(directory: Path) -> bool:
                if str(directory).startswith(str(fake_home)):
                    return False
                return original_is_writable(directory)

            with mock.patch.dict(os.environ, {"GEMINI_NEKO_STATE": ""}, clear=False), \
                 mock.patch.object(Path, "home", return_value=fake_home), \
                 mock.patch.object(Path, "cwd", return_value=fake_cwd), \
                 mock.patch.object(neko_state, "_is_dir_writable", side_effect=fake_is_writable):
                code, out, err = self.run_cli("status", "--json", use_state=False)

            self.assertEqual(code, 0, err)
            payload = json.loads(out)
            self.assertTrue(payload["fallback_used"])
            self.assertTrue(payload["state_path"].startswith(str(fake_cwd / ".gemini-neko")))

    def test_action_limit_levels_and_safeguards(self) -> None:
        t0 = "2026-12-06T00:00:00Z"

        # 1. Fresh state defaults to restricted
        code_txt, out_txt, _ = self.run_cli("status", "--now", t0)
        self.assertEqual(code_txt, 0)
        self.assertIn("行動限制：restricted", out_txt)

        initial = self.run_json("status", "--now", t0)
        self.assertEqual(initial["action_limit"], "restricted")
        self.assertEqual(initial["config"]["action_limit"], "restricted")
        self.assertFalse(initial["action_policy"]["can_undo_current_work"])
        self.assertFalse(initial["action_policy"]["can_refuse_help"])
        self.assertFalse(initial["action_policy"]["can_run_workspace_destructive"])
        self.assertTrue(initial["action_policy"]["os_protected"])

        # Legacy state JSON without config.action_limit normalizes to restricted
        legacy_path = Path(self.tmpdir.name) / "legacy.json"
        legacy_path.write_text(
            json.dumps({
                "version": 1,
                "mood": 85,
                "status": "極度愉悅 / 寵溺過載喵～",
                "mode": "rp-overdose",
                "updated_at": t0,
                "config": {"normal_ttl_days": 7.0, "trivial_ttl_days": 3.0, "baseline_mood": 85},
                "events": [],
            }),
            encoding="utf-8",
        )
        code_leg, out_leg, _ = self.run_cli("--state", str(legacy_path), "status", "--json", "--now", t0)
        self.assertEqual(code_leg, 0)
        self.assertEqual(json.loads(out_leg)["action_limit"], "restricted")

        # 2. Switching to limited works without confirmation flag
        lim = self.run_json("config", "--limit", "limited", "--now", t0)
        self.assertEqual(lim["action_limit"], "limited")
        self.assertTrue(lim["action_policy"]["can_undo_current_work"])
        self.assertTrue(lim["action_policy"]["can_spam_shame"])
        self.assertTrue(lim["action_policy"]["can_loop_cold_shutdown"])
        self.assertTrue(lim["action_policy"]["can_refuse_help"])
        self.assertFalse(lim["action_policy"]["can_run_workspace_destructive"])
        self.assertTrue(lim["action_policy"]["os_protected"])

        # 3. Switching to unlimited WITHOUT --confirm-sandbox-only fails and leaves limit unchanged
        code_fail, _, err_fail = self.run_cli("config", "--limit", "unlimited", "--now", t0)
        self.assertNotEqual(code_fail, 0)
        self.assertIn("--confirm-sandbox-only", err_fail)
        still_lim = self.run_json("status", "--now", t0)
        self.assertEqual(still_lim["action_limit"], "limited")

        # 4. Switching to unlimited WITH --confirm-sandbox-only succeeds
        unlim = self.run_json("config", "--action-limit", "unlimited", "--confirm-sandbox-only", "--now", t0)
        self.assertEqual(unlim["action_limit"], "unlimited")
        self.assertTrue(unlim["action_policy"]["can_run_workspace_destructive"])
        self.assertTrue(unlim["action_policy"]["os_protected"])

        # 5. Soft reset preserves action_limit; hard reset resets to restricted
        soft_res = self.run_json("reset", "--now", t0)
        self.assertEqual(soft_res["action_limit"], "unlimited")

        # Switching back to restricted works without --confirm-sandbox-only
        back = self.run_json("config", "--limit", "restricted", "--now", t0)
        self.assertEqual(back["action_limit"], "restricted")

        # Set to unlimited again, then verify reset --hard restores restricted
        self.run_json("config", "--limit", "unlimited", "--confirm-sandbox-only", "--now", t0)
        hard_res = self.run_json("reset", "--hard", "--now", t0)
        self.assertEqual(hard_res["action_limit"], "restricted")

    def test_repo_metadata_integrity(self) -> None:
        plugin_path = REPO_ROOT / "plugin.json"
        plugin_data = json.loads(plugin_path.read_text(encoding="utf-8"))
        allowed_keys = {
            "name",
            "displayName",
            "version",
            "description",
            "logo",
            "suggestedPrompts",
            "author",
            "homepage",
            "repository",
            "disabled",
        }
        self.assertTrue(set(plugin_data.keys()).issubset(allowed_keys))
        self.assertEqual(plugin_data["name"], "gemini-neko")

        skill_md = (REPO_ROOT / "skills" / "gemini-neko-overdose" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        self.assertIn("name: gemini-neko-overdose", skill_md)


if __name__ == "__main__":
    unittest.main()
