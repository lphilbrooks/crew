"""Model catalogue tests: naming a model, efforts, role names, and the list in SKILL.md.

No vendor CLIs needed. Run from the repo root:  python -m unittest tests.test_models -v
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CREW = ROOT / "skills" / "crew" / "scripts" / "crew.py"
sys.path.insert(0, str(CREW.parent))
import crew  # noqa: E402

CFG = json.loads((ROOT / "skills" / "crew" / "assets" / "config.default.json").read_text(encoding="utf-8"))
CFG["model_refresh_hours"] = 0  # never ask the real CLIs for their model lists


class Naming(unittest.TestCase):
    def spec(self, ref):
        return crew.spec_str(crew.expand_agent(CFG, ref)[0])

    def test_names_and_efforts(self):
        cases = {
            "gemini-flash": "agy:gemini-4-hydrogen-medium",
            "gemini-flash@high": "agy:gemini-4-hydrogen-high",
            "gemini flash medium": "agy:gemini-4-hydrogen-medium",
            "Gemini Flash low effort": "agy:gemini-4-hydrogen-low",
            "flash": "agy:gemini-4-hydrogen-medium",
            "neon": "agy:gemini-4-neon-high",
            "neon@low": "agy:gemini-4-neon-low",
            "carbon via agy": "agy:gemini-4-carbon-high",
            "fable": "claude:claude-fable-5-2@high",
            "claude fable medium": "claude:claude-fable-5-2@medium",
            "claude-fable-5-1": "claude:claude-fable-5-1@high",
            "gpt-6-astra": "codex:gpt-6-astra@high",
            "astra@persistent": "codex:gpt-6.3-astra@persistent",
            "gemini neon xhigh": "agy:gemini-4-neon-xhigh",
            "hydrogen": "agy:gemini-4-hydrogen-medium",
            "gemini": "agy:gemini-4-hydrogen-medium",
            "hydrogen@xhigh": "agy:gemini-4-hydrogen-xhigh",
            "gemini hydrogen low": "agy:gemini-4-hydrogen-low",
            "carbon": "agy:gemini-4-carbon-high",
            "gemini 4 carbon medium": "agy:gemini-4-carbon-medium",
            "carbon via api": "api:gemini/gemini-4-carbon@high",
            "opus via agy": "agy:claude-opus-5-5-high",
            "codex": "codex:gpt-6.2-sol@high",
            "gpt-6.1-sol": "codex:gpt-6.1-sol@high",
            "astra": "codex:gpt-6.3-astra@high",
            "luna": "codex:gpt-6-luna@medium",
            "terra": "codex:gpt-6.1-terra@medium",
            "codex terra high": "codex:gpt-6.1-terra@high",
            "sol@ultra": "codex:gpt-6.2-sol@ultra",
            "gpt-6-sol": "codex:gpt-6-sol@high",
            "gpt-5.6-terra": "codex:gpt-5.6-terra@medium",
            "codex-light": "codex:gpt-6.1-terra@medium",
            "sol xhigh": "codex:gpt-6.2-sol@xhigh",
            "claude opus": "claude:claude-opus-5-5@high",
            "haiku": "claude:claude-haiku-5-5@medium",
        }
        for ref, want in cases.items():
            self.assertEqual(self.spec(ref), want, ref)

    def test_specs_and_aliases_still_work(self):
        self.assertEqual(self.spec("codex:gpt-6.1-sol@low"), "codex:gpt-6.1-sol@low")
        self.assertEqual(self.spec("google-fast"), "agy:gemini-4-hydrogen-medium")
        self.assertEqual(self.spec("google-cheap"), "agy:gemini-4-hydrogen-low")
        self.assertEqual(self.spec("google-strong"), "agy:gemini-4-carbon-high")
        self.assertEqual(self.spec("codex-strong"), "codex:gpt-6.2-sol@high")
        self.assertEqual(self.spec("google-neon"), "agy:gemini-4-neon-high")
        self.assertEqual(self.spec("claude-frontier"), "claude:claude-fable-5-2@high")

    def test_unknown_effort_refused(self):
        with self.assertRaises(crew.CrewError) as e:
            crew.expand_agent(CFG, "carbon@max")
        self.assertIn("low | medium | high", str(e.exception))
        with self.assertRaises(crew.CrewError):
            crew.expand_agent(CFG, "sol@none")
        with self.assertRaises(crew.CrewError):
            crew.expand_agent(CFG, "luna@ultra")  # Codex offers ultra only on Sol, Astra and Terra
        with self.assertRaises(crew.CrewError):
            crew.expand_agent(CFG, "luna@none")  # Codex no longer offers none
        with self.assertRaises(crew.CrewError) as e:
            crew.expand_agent(CFG, "gemini carbon xhigh")
        self.assertIn("not 'xhigh'", str(e.exception))

    def test_unknown_name_points_to_models(self):
        with self.assertRaises(crew.CrewError) as e:
            crew.expand_agent(CFG, "gemini nebula")
        self.assertIn("crew.py models", str(e.exception))

    def test_effort_flag_moves_into_agy_model_id(self):
        spec = {"backend": "agy", "model": "gemini-4-carbon-medium", "effort": None}
        self.assertEqual(crew.settle_effort(CFG, spec, "high"),
                         ({"backend": "agy", "model": "gemini-4-carbon-high", "effort": None}, None))
        with self.assertRaises(crew.CrewError):
            crew.settle_effort(CFG, spec, "xhigh")

    def test_effort_flag_on_codex_and_unknown_models(self):
        spec = {"backend": "codex", "model": "gpt-6-luna", "effort": "medium"}
        self.assertEqual(crew.settle_effort(CFG, spec, "low")[1], "low")
        with self.assertRaises(crew.CrewError):
            crew.settle_effort(CFG, spec, "ultra")
        other = {"backend": "codex", "model": "gpt-7-preview", "effort": None}
        self.assertEqual(crew.settle_effort(CFG, other, "ultra"), (other, "ultra"))

    def test_names_are_unique(self):
        seen = {}
        for key, entry in crew.catalogue(CFG).items():
            for name in [key] + entry.get("names", []):
                n = crew.norm_name(name)
                self.assertNotIn(n, seen, f"{name} is used by {seen.get(n)} and {key}")
                seen[n] = key

    def test_default_effort_is_listed(self):
        for key, entry in crew.catalogue(CFG).items():
            if entry.get("efforts"):
                self.assertIn(entry["default_effort"], entry["efforts"], key)

    def test_role_aliases_resolve(self):
        for alias in CFG["agents"].values():
            crew.expand_agent(CFG, alias)
        for role in CFG["roles"].values():
            crew.expand_agent(CFG, role["agent"])
        for name, role in CFG["role_names"].items():
            self.assertIn(role, CFG["roles"], name)


class SkillTable(unittest.TestCase):
    def test_every_model_is_in_skill_md(self):
        text = (ROOT / "skills" / "crew" / "SKILL.md").read_text(encoding="utf-8")
        section = text.split("### Naming a model", 1)[1].split("\n#", 1)[0]
        rows = [l for l in section.splitlines() if l.startswith("| `")]
        named = {n for row in rows for n in re.findall(r"`([^`]+)`", row.split("|")[1])}
        self.assertEqual(named, set(crew.catalogue(CFG)))
        for row in rows:
            cells = [c.strip() for c in row.split("|")[1:-1]]
            for key in re.findall(r"`([^`]+)`", cells[0]):
                entry = CFG["models"][key]
                self.assertEqual(cells[1], entry["backend"], key)
                efforts = entry.get("efforts") or []
                if efforts:
                    listed = [e.strip() for e in cells[2].split(",")]
                    self.assertEqual(listed[0], entry["default_effort"], key)
                    self.assertEqual(sorted(listed), sorted(efforts), key)


class AgyQuota(unittest.TestCase):
    def test_agy_limits_are_per_model(self):
        key = lambda ref: crew.quota_key(crew.expand_agent(CFG, ref)[0])  # noqa: E731
        self.assertEqual(key("hydrogen@low"), "agy:gemini-4-hydrogen")
        self.assertEqual(key("hydrogen@xhigh"), "agy:gemini-4-hydrogen")
        self.assertEqual(key("google-cheap"), "agy:gemini-4-hydrogen")
        self.assertEqual(key("neon"), "agy:gemini-4-neon")
        self.assertEqual(key("carbon"), "agy:gemini-4-carbon")
        self.assertEqual(key("codex"), "codex")
        self.assertEqual(key("carbon via api"), "gemini")

    def test_research_falls_back_to_neon_when_hydrogen_is_limited(self):
        research = CFG["roles"]["research"]["agent"]
        quota = {"agy:gemini-4-hydrogen": {"limited_until": 4102444800}}
        saved, crew.backend_cmd = crew.backend_cmd, (lambda c, b: [b])
        try:
            spec, _, _ = crew.choose_agent(CFG, research, caller="claude", quota=quota)
        finally:
            crew.backend_cmd = saved
        self.assertEqual(crew.spec_str(spec), "agy:gemini-4-neon-medium")


class ModelsCommand(unittest.TestCase):
    def test_offline_list(self):
        r = subprocess.run([sys.executable, str(CREW), "models", "--offline"], capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("neon", r.stdout)
        self.assertIn("gemini-4-neon-<effort>", r.stdout)
        self.assertIn("*medium", r.stdout)

    def test_missing_model_points_to_lookalike(self):
        import contextlib
        import io
        import types
        offered = [{"slug": s, "description": ""} for s in
                   ("gemini-4-hydrogen-medium", "gemini-4-neon", "gemini-4-carbon-high")]
        tmp = tempfile.TemporaryDirectory()
        saved = (crew.backend_cmd, crew.agy_models, crew.codex_models, crew.load_config, crew.opencode_models,
                 crew.MODELS_LIVE, crew.in_sandbox)
        crew.opencode_models = lambda cfg: None
        crew.backend_cmd = lambda cfg, b: [b] if b == "agy" else None
        crew.agy_models = lambda cfg: offered
        crew.codex_models = lambda hidden=False: None
        crew.load_config = lambda: dict(CFG, model_refresh_hours=24)
        crew.MODELS_LIVE = Path(tmp.name) / "models-live.json"
        crew.in_sandbox = lambda: None
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                crew.cmd_models(types.SimpleNamespace(offline=False))
        finally:
            (crew.backend_cmd, crew.agy_models, crew.codex_models, crew.load_config, crew.opencode_models,
             crew.MODELS_LIVE, crew.in_sandbox) = saved
            tmp.cleanup()
        text = out.getvalue()
        self.assertIn("neon (gemini-4-neon-{effort}) is not offered by your agy; it offers gemini-4-neon", text)
        self.assertIn("agy-opus (claude-opus-5-5-{effort}) is not offered", text)
        self.assertNotIn("hydrogen (", text)
        self.assertNotIn("carbon (", text)
        self.assertNotIn("carbon-api (", text)  # api models are not checked against agy


class LiveModels(unittest.TestCase):
    """The model lists the CLIs offer now: cached, refreshed, never replaced by a failed answer."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.saved = (crew.backend_cmd, crew.agy_models, crew.MODELS_LIVE, crew.in_sandbox, crew.codex_home)
        crew.backend_cmd = lambda cfg, b: [b]
        crew.MODELS_LIVE = base / "models-live.json"
        crew.in_sandbox = lambda: None
        crew.codex_home = lambda: base / "codex"
        (base / "codex").mkdir()
        (base / "codex" / "models_cache.json").write_text(json.dumps({"models": [
            {"slug": "gpt-6.2-sol", "visibility": "list"},
            {"slug": "gpt-5.6-sol", "visibility": "hide", "upgrade": {"model": "gpt-6.2-sol"}}]}))
        self.calls = 0
        self.answer = [{"slug": "gemini-4-hydrogen-medium"}, {"slug": "gemini-4-carbon-high"}]

        def agy(cfg):
            self.calls += 1
            return self.answer
        crew.agy_models = agy
        self.cfg = dict(CFG, model_refresh_hours=24)

    def tearDown(self):
        crew.backend_cmd, crew.agy_models, crew.MODELS_LIVE, crew.in_sandbox, crew.codex_home = self.saved
        self.tmp.cleanup()

    def test_cached_for_a_day(self):
        self.assertEqual(crew.live_models(self.cfg)["agy"], {"gemini-4-hydrogen-medium", "gemini-4-carbon-high"})
        crew.live_models(self.cfg)
        self.assertEqual(self.calls, 1)
        crew.live_models(self.cfg, refresh=True, quiet=True)
        self.assertEqual(self.calls, 2)

    def test_failed_or_sandboxed_answer_keeps_the_list(self):
        crew.live_models(self.cfg)
        self.answer = []
        self.assertIn("agy", crew.live_models(self.cfg, refresh=True))
        crew.in_sandbox = lambda: "Claude Code's sandbox"
        self.answer = [{"slug": "other"}]
        self.assertEqual(crew.live_models(self.cfg, refresh=True)["agy"],
                         {"gemini-4-hydrogen-medium", "gemini-4-carbon-high"})

    def test_off_when_refresh_hours_is_zero(self):
        self.assertEqual(crew.live_models(CFG), {})
        self.assertEqual(self.calls, 0)

    def test_routing_skips_dropped_models_and_follows_successors(self):
        ref = ["agy:gemini-4-argon-high", "agy:gemini-4-carbon-high"]
        spec, _, note = crew.choose_agent(self.cfg, ref)
        self.assertEqual(crew.spec_str(spec), "agy:gemini-4-carbon-high")
        self.assertIn("no longer offered", note)
        spec, _, note = crew.choose_agent(self.cfg, "codex:gpt-5.6-sol@high", explicit=True)
        self.assertEqual(crew.spec_str(spec), "codex:gpt-6.2-sol@high")
        self.assertIn("successor", note)
        # When nothing is offered, the first candidate still runs rather than failing outright.
        spec, _, note = crew.choose_agent(self.cfg, "agy:gemini-9-made-up-high", explicit=True)
        self.assertEqual(spec["model"], "gemini-9-made-up-high")
        self.assertIn("trying the first anyway", note)


class CodexVersion(unittest.TestCase):
    def test_older_cli_than_model_cache_is_flagged(self):
        tmp = tempfile.TemporaryDirectory()
        (Path(tmp.name) / "models_cache.json").write_text(json.dumps({"client_version": "0.177.3", "models": []}))
        saved, crew.codex_home = crew.codex_home, (lambda: Path(tmp.name))
        try:
            self.assertIn("0.177.3", crew.codex_cli_behind("codex-cli 0.163.0"))
            self.assertIsNone(crew.codex_cli_behind("codex-cli 0.177.3"))
            self.assertIsNone(crew.codex_cli_behind("something odd"))
        finally:
            crew.codex_home = saved
            tmp.cleanup()


class FindsUnlistedInstalls(unittest.TestCase):
    def test_nvm_install_off_path(self):
        import os
        import stat
        tmp = tempfile.TemporaryDirectory()
        bindir = Path(tmp.name) / ".nvm" / "versions" / "node" / "v24.7.0" / "bin"
        bindir.mkdir(parents=True)
        name = "codexfake.cmd" if crew.IS_WIN else "codexfake"
        (bindir / name).write_text("#!/usr/bin/env node\n")
        (bindir / name).chmod(0o755)
        (bindir / ("node.exe" if crew.IS_WIN else "node")).write_text("")
        (bindir / ("node.exe" if crew.IS_WIN else "node")).chmod(stat.S_IRWXU)
        saved = os.environ.get("NVM_DIR")
        os.environ["NVM_DIR"] = str(Path(tmp.name) / ".nvm")
        try:
            found = crew.backend_cmd({}, "codexfake")
        finally:
            if saved is None:
                os.environ.pop("NVM_DIR")
            else:
                os.environ["NVM_DIR"] = saved
            tmp.cleanup()
        self.assertIsNotNone(found)
        if not crew.IS_WIN:
            self.assertEqual([Path(x).name for x in found], ["node", "codexfake"])


if __name__ == "__main__":
    unittest.main()
