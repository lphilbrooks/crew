"""Model catalogue tests: naming a model, efforts, role names, and the list in SKILL.md.

No vendor CLIs needed. Run from the repo root:  python -m unittest tests.test_models -v
"""
import json
import re
import subprocess
import sys
import tempfile
import types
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
            "gemini carbon medium": "agy:gemini-4-carbon-medium",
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
                 crew.MODELS_LIVE, crew.in_sandbox, crew.fetch_models_dev)
        crew.fetch_models_dev = lambda cfg: None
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
             crew.MODELS_LIVE, crew.in_sandbox, crew.fetch_models_dev) = saved
            tmp.cleanup()
        text = out.getvalue()
        self.assertIn("neon (gemini-4-neon-{effort}) is not offered by your agy; it offers gemini-4-neon", text)
        self.assertIn("agy-opus (claude-opus-5-5-{effort}) is not offered", text)
        self.assertNotIn("hydrogen (", text)
        self.assertNotIn("carbon (", text)
        self.assertNotIn("carbon-api (", text)  # api models are not checked against agy


class LiveModels(unittest.TestCase):
    """The model lists the CLIs offer: read from files, refreshed in the background, never replaced
    by a failed answer; and model names that follow the newest version."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.saved = (crew.backend_cmd, crew.agy_models, crew.MODELS_LIVE, crew.in_sandbox, crew.codex_home,
                      crew.refresh_in_background, crew.subprocess.run)
        crew.backend_cmd = lambda cfg, b: [b]
        crew.MODELS_LIVE = base / "models-live.json"
        crew.in_sandbox = lambda: None
        crew.codex_home = lambda: base / "codex"
        self.background = 0

        def bg():
            self.background += 1
        crew.refresh_in_background = bg
        self.saved_fetch = crew.fetch_models_dev
        crew.fetch_models_dev = lambda cfg: None
        real_run = self.saved[6]

        def fake_run(cmd, *a, **kw):  # `codex --version` during a refresh
            if cmd[:1] == ["codex"] and cmd[-1:] == ["--version"]:
                return types.SimpleNamespace(returncode=0, stdout=f"codex-cli {self.codex_cli}".encode(), stderr=b"")
            return real_run(cmd, *a, **kw)
        crew.subprocess.run = fake_run
        self.codex_cli = "0.177.3"
        (base / "codex").mkdir()
        (base / "codex" / "models_cache.json").write_text(json.dumps({"client_version": "0.177.3", "models": [
            {"slug": "gpt-6.3-sol", "visibility": "list", "default_reasoning_level": "low",
             "supported_reasoning_levels": [{"effort": e} for e in ("low", "medium", "high", "xhigh")]},
            {"slug": "gpt-6.2-sol", "visibility": "list"},
            {"slug": "gpt-6.10-luna", "visibility": "list", "supported_reasoning_levels": ["low", "medium"]},
            {"slug": "gpt-6.9-luna", "visibility": "list"},
            {"slug": "gpt-7.0-sol-preview", "visibility": "list"},
            {"slug": "gpt-9-sol", "visibility": "hide"},
            {"slug": "gpt-5.6-sol", "visibility": "hide", "upgrade": {"model": "gpt-6.3-sol"}}]}))
        self.calls = 0
        self.answer = [{"slug": s} for s in ("gemini-4-hydrogen-medium", "gemini-4-carbon-high", "gemini-4-carbon-low",
                                             "gemini-5-carbon-medium", "gemini-5-carbon-xhigh", "gemini-6-carbon")]

        def agy(cfg):
            self.calls += 1
            return self.answer
        crew.agy_models = agy
        self.cfg = dict(CFG, model_refresh_hours=24)

    def tearDown(self):
        (crew.backend_cmd, crew.agy_models, crew.MODELS_LIVE, crew.in_sandbox, crew.codex_home,
         crew.refresh_in_background, crew.subprocess.run) = self.saved
        crew.fetch_models_dev = self.saved_fetch
        self.tmp.cleanup()

    def test_runs_never_wait_for_a_refresh(self):
        self.assertNotIn("agy", crew.live_models(self.cfg))
        self.assertEqual((self.calls, self.background), (0, 1))
        crew.live_models(self.cfg, refresh=True, quiet=True)
        self.assertEqual(self.calls, 1)
        self.assertIn("gemini-5-carbon-medium", crew.live_models(self.cfg)["agy"])
        self.assertEqual((self.calls, self.background), (1, 1))  # fresh now: no more refreshes

    def test_failed_or_sandboxed_answer_keeps_the_list(self):
        crew.live_models(self.cfg, refresh=True, quiet=True)
        self.answer = []
        self.assertIn("agy", crew.live_models(self.cfg, refresh=True))
        crew.in_sandbox = lambda: "Claude Code's sandbox"
        self.answer = [{"slug": "other"}]
        self.assertIn("gemini-5-carbon-medium", crew.live_models(self.cfg, refresh=True)["agy"])

    def test_off_when_refresh_hours_is_zero(self):
        self.assertEqual(crew.live_models(CFG), {})
        self.assertEqual(crew.catalogue(CFG)["sol"]["model"], CFG["models"]["sol"]["model"])
        self.assertEqual((self.calls, self.background), (0, 0))

    def spec(self, ref):
        return crew.spec_str(crew.expand_agent(self.cfg, ref)[0])

    def test_names_follow_the_newest_version(self):
        crew.live_models(self.cfg, refresh=True, quiet=True)
        self.assertEqual(self.spec("sol"), "codex:gpt-6.3-sol@high")  # crew's default effort kept
        self.assertEqual(self.spec("sol@xhigh"), "codex:gpt-6.3-sol@xhigh")
        with self.assertRaises(crew.CrewError):
            crew.expand_agent(self.cfg, "sol@ultra")  # efforts come from codex's list for 6.3
        self.assertEqual(self.spec("luna"), "codex:gpt-6.10-luna@medium")  # 6.10 > 6.9; hidden gpt-9 ignored
        self.assertEqual(self.spec("codex-strong"), "codex:gpt-6.3-sol@high")
        self.assertEqual(self.spec("carbon"), "agy:gemini-5-carbon-medium")  # high not offered for 5
        self.assertEqual(self.spec("carbon@xhigh"), "agy:gemini-5-carbon-xhigh")
        self.assertEqual(crew.catalogue(self.cfg)["carbon"]["pinned"], "gemini-4-carbon-{effort}")
        self.assertEqual(self.spec("hydrogen"), "agy:gemini-4-hydrogen-medium")
        self.assertEqual(self.spec("neon"), "agy:gemini-4-neon-high")  # nothing offered: pinned model kept

    def test_older_codex_cli_keeps_pinned_models(self):
        self.codex_cli = "0.163.0"
        crew.live_models(self.cfg, refresh=True, quiet=True)
        self.assertEqual(self.spec("sol"), "codex:gpt-6.2-sol@high")
        self.assertEqual(self.spec("carbon"), "agy:gemini-5-carbon-medium")  # agy still follows
        self.assertIn("older", crew.catalogue(self.cfg)["sol"]["held"])
        self.codex_cli = "0.177.1"  # same release, older patch: follows
        crew.live_models(self.cfg, refresh=True, quiet=True)
        self.assertEqual(self.spec("sol"), "codex:gpt-6.3-sol@high")

    def test_exact_ids_work_as_names(self):
        crew.live_models(self.cfg, refresh=True, quiet=True)
        self.assertEqual(self.spec("gpt-6.2-sol"), "codex:gpt-6.2-sol@high")
        self.assertEqual(self.spec("gpt-6.2-sol@low"), "codex:gpt-6.2-sol@low")
        self.assertEqual(self.spec("gpt-7.0-sol-preview"), "codex:gpt-7.0-sol-preview")
        self.assertEqual(self.spec("gemini-4-carbon-low"), "agy:gemini-4-carbon-low")
        self.assertEqual(self.spec("gemini-5-carbon@xhigh"), "agy:gemini-5-carbon-xhigh")
        self.assertEqual(self.spec("gemini-5-carbon"), "agy:gemini-5-carbon-medium")
        with self.assertRaises(crew.CrewError):
            crew.expand_agent(self.cfg, "gemini-5-carbon@low")
        self.assertEqual(self.spec("claude-fable-5-9"), "claude:claude-fable-5-9@high")
        with self.assertRaises(crew.CrewError):
            crew.expand_agent(self.cfg, "gpt-99-made-up")

    def test_models_dev_is_the_fallback_where_a_cli_gives_no_list(self):
        crew.fetch_models_dev = lambda cfg: {"claude": ["claude-fable-5-2", "claude-fable-5-3", "claude-opus-5-5"],
                                              "codex": ["gpt-9-sol"], "agy": ["gemini-7-neon"]}
        try:
            crew.live_models(self.cfg, refresh=True, quiet=True)
        finally:
            crew.fetch_models_dev = self.saved_fetch
        self.assertEqual(self.spec("fable"), "claude:claude-fable-5-3@high")  # claude: models.dev only
        self.assertEqual(self.spec("claude-frontier"), "claude:claude-fable-5-3@high")
        self.assertEqual(self.spec("claude-fable-5-2"), "claude:claude-fable-5-2@high")  # exact id, family effort
        self.assertEqual(self.spec("opus"), "claude:claude-opus-5-5@high")
        self.assertEqual(self.spec("sol"), "codex:gpt-6.3-sol@high")  # codex's own list wins
        self.assertEqual(self.spec("neon"), "agy:gemini-4-neon-high")  # agy's own list wins: no neon there
        self.assertEqual(crew.catalogue(self.cfg)["fable"]["source"], "models.dev")
        # Without agy's own list, agy names fall back to models.dev too.
        crew.MODELS_LIVE.write_text(json.dumps({"lists": {"models.dev": {"agy": ["gemini-7-neon"]}}}))
        self.assertEqual(self.spec("neon"), "agy:gemini-7-neon-high")
        # models.dev never makes a model count as no longer offered.
        spec, _, note = crew.choose_agent(self.cfg, "agy:gemini-4-neon-high", explicit=True)
        self.assertEqual((spec["model"], note), ("gemini-4-neon-high", None))

    def test_routing_skips_dropped_models_and_follows_successors(self):
        crew.live_models(self.cfg, refresh=True, quiet=True)
        ref = ["agy:gemini-4-argon-high", "agy:gemini-4-carbon-high"]
        spec, _, note = crew.choose_agent(self.cfg, ref)
        self.assertEqual(crew.spec_str(spec), "agy:gemini-4-carbon-high")
        self.assertIn("no longer offered", note)
        spec, _, note = crew.choose_agent(self.cfg, "codex:gpt-5.6-sol@high", explicit=True)
        self.assertEqual(crew.spec_str(spec), "codex:gpt-6.3-sol@high")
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
