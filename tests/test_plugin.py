"""Comprehensive offline test suite for the LinkedIn Studio universal plugin."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = PLUGIN_ROOT / "skills" / "linkedin-studio"
SCRIPTS_DIR = SKILL_DIR / "scripts"
REFS_DIR = SKILL_DIR / "references"

if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from tools import (  # noqa: E402
    check_boolean_tool,
    check_copy_tool,
    detect_tool,
    hooks_tool,
    humanize_tool,
    profile_status_tool,
)


def _load_plugin_module():
    spec = importlib.util.spec_from_file_location("linkedin_studio_plugin", PLUGIN_ROOT / "__init__.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["linkedin_studio_plugin"] = mod
    spec.loader.exec_module(mod)
    return mod


class FakePluginContext:
    def __init__(self, config: dict | None = None) -> None:
        self.config = config or {}
        self.tools: dict[str, dict] = {}
        self.skills: dict[str, dict] = {}
        self.unload_cbs = []

    def get_config(self, key: str, default=None):
        return self.config.get(key, default)

    def on_unload(self, cb):
        self.unload_cbs.append(cb)

    def register_tool(self, *, name, toolset, schema, handler, description):
        self.tools[name] = {
            "toolset": toolset,
            "schema": schema,
            "handler": handler,
            "description": description,
        }

    def register_skill(self, name, path, description=""):
        self.skills[name] = {"path": Path(path), "description": description}


class TestManifestsAndRegistration(unittest.TestCase):
    def test_json_manifests_valid(self):
        manifests = [
            PLUGIN_ROOT / "plugin.json",
            PLUGIN_ROOT / ".claude-plugin" / "plugin.json",
            PLUGIN_ROOT / ".claude-plugin" / "marketplace.json",
            PLUGIN_ROOT / ".cursor-plugin" / "plugin.json",
            PLUGIN_ROOT / ".codex-plugin" / "plugin.json",
        ]
        for path in manifests:
            self.assertTrue(path.is_file(), f"Missing manifest: {path}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("name", data)

    def test_hermes_register_matches_plugin_yaml(self):
        yaml_text = (PLUGIN_ROOT / "plugin.yaml").read_text(encoding="utf-8")
        declared_tools = re.findall(r"^\s*-\s+(linkedin_studio_\w+)\s*$", yaml_text, re.MULTILINE)
        self.assertEqual(len(declared_tools), 6)

        mod = _load_plugin_module()
        ctx = FakePluginContext({"daily_invite_cap": 15})
        mod.register(ctx)

        self.assertEqual(set(ctx.tools.keys()), set(declared_tools))
        self.assertEqual(set(ctx.skills.keys()), {"linkedin-studio", "linkedin-studio-setup"})
        for skill_name, meta in ctx.skills.items():
            self.assertTrue(meta["path"].is_file(), f"Missing SKILL.md for {skill_name}")

        # Verify host config wiring reaches tool handler
        raw = ctx.tools["linkedin_studio_check_copy"]["handler"](
            {"text": "Saw your Go latency post from last week. I recruit backend staff engineers in Berlin.", "channel": "invite"}
        )
        res = json.loads(raw)
        self.assertTrue(res["ok"])
        self.assertEqual(res["status"], "PASS")
        self.assertIn("15/day", res["manual_safety_reminder"])

    def test_skill_frontmatter_and_description_length(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
        self.assertIsNotNone(m)
        fm = m.group(1)
        self.assertIn("name: linkedin-studio", fm)
        dm = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)
        self.assertIsNotNone(dm)
        desc = dm.group(1).strip()
        self.assertLess(len(desc), 60, f"Description too long ({len(desc)} chars): {desc}")
        self.assertLess(len(text.splitlines()), 150)

    def test_all_references_have_upstream_comment(self):
        refs = sorted(REFS_DIR.glob("*.md"))
        self.assertGreaterEqual(len(refs), 9)
        for ref in refs:
            first_line = ref.read_text(encoding="utf-8").splitlines()[0]
            self.assertTrue(
                first_line.startswith("<!-- Upstream sources:"),
                f"{ref.name} missing line-1 upstream source comment",
            )


class TestHumanizerAndDetector(unittest.TestCase):
    def test_merged_lexicon_and_url_protection(self):
        draft = (
            "\ufeffI hope this finds you well. It's not just hiring \u2014 it's a robust, seamless journey. "
            "It's worth noting that our team delves into talent pools and utilises cutting-edge tools. "
            "See https://example.com/delve-leverage/robust-path for details."
        )
        res = json.loads(humanize_tool({"text": draft}))
        self.assertTrue(res["ok"])
        cleaned = res["cleaned_text"]
        self.assertIn("https://example.com/delve-leverage/robust-path", cleaned)
        self.assertNotIn("\ufeff", cleaned)
        self.assertNotIn("\u2014", cleaned)
        self.assertNotIn("delves into", cleaned.lower())
        self.assertNotIn("utilises", cleaned.lower())
        self.assertNotIn("it's worth noting that", cleaned.lower())
        self.assertGreaterEqual(res["report"]["artefacts_removed"], 8)
        watch_terms = [w["term"].lower() for w in res["report"]["watch"]]
        self.assertIn("i hope this finds you well", watch_terms)
        self.assertGreaterEqual(len(res["report"]["structures"]), 1)

    def test_detect_before_after_improves(self):
        before = (
            "It's not just recruiting \u2014 it's a robust, seamless journey into modern hiring. "
            "Moreover, we leverage cutting-edge methodologies to delve into nuanced landscapes. "
            "Furthermore, this paradigm shift fosters unparalleled synergy across every organization. "
            "Ultimately, it is a testament to our unwavering commitment to transformative excellence."
        )
        after = (
            "We cut backend time-to-offer from 61 days to 24 days last quarter at Acme.\n\n"
            "Most teams don't have a sourcing problem. They have a slow debrief problem.\n\n"
            "Our hiring managers sat on feedback for 9 days on average. By the time we called our top "
            "two Postgres engineers back, Stripe and Datadog had already sent offers. So we put a 24-hour "
            "written scorecard rule on every panel, cut two redundant rounds, and let engineers pair on "
            "a real 60-minute bug instead of whiteboard trivia. That single change lifted offer acceptance "
            "from 54% to 86% across 14 hires."
        )
        res = json.loads(detect_tool({"text": before, "compare_text": after}))
        self.assertTrue(res["ok"])
        self.assertEqual(res["before"]["verdict"], "FLAGGED")
        self.assertEqual(res["after"]["verdict"], "PASS")
        self.assertGreater(res["delta"], 50.0)


class TestHooksCopyAndBooleanQA(unittest.TestCase):
    def test_hooks_catalog(self):
        all_h = json.loads(hooks_tool({}))
        self.assertTrue(all_h["ok"])
        self.assertEqual(all_h["count"], 21)

        subset = json.loads(hooks_tool({"ids": [1, 5, 10]}))
        self.assertEqual(subset["count"], 3)

        filtered = json.loads(hooks_tool({"query": "save"}))
        self.assertGreaterEqual(filtered["count"], 1)

    def test_copy_qa_channels_and_gates(self):
        # Good invite
        good_inv = json.loads(
            check_copy_tool(
                {"text": "Loved your writeup on Postgres partitioning last week. I recruit Staff backend engineers in London.", "channel": "invite"}
            )
        )
        self.assertEqual(good_inv["status"], "PASS")
        self.assertTrue(good_inv["invite_cap_label"].endswith("/200]"))

        # Invite with ask -> FAIL
        bad_inv = json.loads(
            check_copy_tool(
                {"text": "Saw your profile. Worth a quick 15-min call next week?", "channel": "invite"}
            )
        )
        self.assertEqual(bad_inv["status"], "FAIL")

        # Email without opt-out -> FAIL; with opt-out -> PASS
        no_opt = json.loads(
            check_copy_tool(
                {"text": "Hi Sam, I saw your Kafka talk at QCon. We're hiring a Staff Data Engineer in NYC ($210k-$240k). Want the brief?", "channel": "candidate_email"}
            )
        )
        self.assertEqual(no_opt["status"], "FAIL")

        with_opt = json.loads(
            check_copy_tool(
                {
                    "text": "Hi Sam, I saw your Kafka talk at QCon. We're hiring a Staff Data Engineer in NYC ([confirm: pay range]). Want the brief?\n\nReply 'stop' and I won't write again.",
                    "channel": "candidate_email",
                }
            )
        )
        self.assertEqual(with_opt["status"], "PASS")
        self.assertEqual(with_opt["confirm_placeholders"], ["[confirm: pay range]"])

        # Gate 4 protected hook -> FAIL
        gate4 = json.loads(
            check_copy_tool(
                {"text": "Fellow Unit 8200 alumni here — saw your work at Acme.", "channel": "invite"}
            )
        )
        self.assertEqual(gate4["status"], "FAIL")
        self.assertTrue(any("Gate 4" in e for e in gate4["errors"]))

    def test_boolean_qa_rules(self):
        good_li = json.loads(
            check_boolean_tool(
                {"query": '("Backend Engineer" OR "Platform Engineer") AND (Go OR Rust) NOT Recruiter', "platform": "linkedin"}
            )
        )
        self.assertEqual(good_li["status"], "PASS")

        bad_li = json.loads(
            check_boolean_tool(
                {"query": 'site:linkedin.com/in/ "Engineer" and Python*', "platform": "linkedin"}
            )
        )
        self.assertEqual(bad_li["status"], "FAIL")
        self.assertGreaterEqual(len(bad_li["errors"]), 3)

        bad_xray = json.loads(
            check_boolean_tool(
                {"query": 'site:linkedin.com/in/ "Staff Engineer" NOT recruiter', "platform": "xray"}
            )
        )
        self.assertEqual(bad_xray["status"], "FAIL")

        gate4_q = json.loads(
            check_boolean_tool(
                {"query": '"Backend Engineer" AND "Class of 2022" AND Python', "platform": "linkedin"}
            )
        )
        self.assertEqual(gate4_q["status"], "FAIL")
        self.assertTrue(any("Gate 4" in e for e in gate4_q["errors"]))

    def test_profile_status_health(self):
        res = json.loads(profile_status_tool({}))
        self.assertTrue(res["ok"])
        self.assertTrue(res["assets"]["slop_json_ok"])
        self.assertTrue(res["assets"]["hooks_json_ok"])
        self.assertEqual(res["assets"]["hook_count"], 21)
        self.assertEqual(res["stray_data_files_in_plugin"], [])
        self.assertGreater(res["voice"]["unfilled_markers"], 0)
        self.assertGreater(res["company"]["unfilled_markers"], 0)


class TestCLIScriptsAndSecurityGrep(unittest.TestCase):
    def test_cli_scripts_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.txt"
            clean = Path(tmp) / "clean.txt"
            draft.write_text(
                "It's not just recruiting \u2014 we leverage robust solutions and delve into talent pools.",
                encoding="utf-8",
            )
            p1 = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "humanize.py"), str(draft), "-o", str(clean), "--report"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(p1.returncode, 0, p1.stderr)
            self.assertTrue(clean.is_file())
            self.assertIn("HUMANIZE REPORT", p1.stderr)

            # detect.py exits 0 by default (resolves scan2 Finding 8)
            p2 = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "detect.py"), str(draft), str(clean)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(p2.returncode, 0, p2.stderr)
            self.assertIn("AI DETECTION PANEL", p2.stdout)

            # --strict exits 1 on non-PASS
            p3 = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "detect.py"), str(draft), "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(p3.returncode, 1)

            # check_copy.py & check_boolean.py
            p4 = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "check_copy.py"), "invite", str(clean), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(p4.returncode, 0)
            self.assertIn('"channel": "invite"', p4.stdout)

            p5 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "check_boolean.py"),
                    "linkedin",
                    '("Backend Engineer" OR "Platform Engineer") AND Go',
                    "--json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(p5.returncode, 0)
            self.assertIn('"status": "PASS"', p5.stdout)

    def test_refusal_only_grep_across_skill_markdown(self):
        banned = re.compile(r"send automatically|scrape|bypass|li_at|session cookie", re.IGNORECASE)
        refusal_words = re.compile(r"never|nothing|refuse|no |zero |not |prohibited|ignore|excluded", re.IGNORECASE)
        for md in SKILL_DIR.rglob("*.md"):
            for i, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
                if banned.search(line):
                    self.assertTrue(
                        refusal_words.search(line),
                        f"Non-refusal banned term at {md.relative_to(PLUGIN_ROOT)}:{i}: {line}",
                    )


if __name__ == "__main__":
    unittest.main()
