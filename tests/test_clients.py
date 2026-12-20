"""Cross-client contract and isolated installer tests, without any user settings."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

from clickup_skills.clients import CONFIG_CLIENTS, render_config, skill_directory

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("skill_installer", ROOT / "scripts/install_skills.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class ClientContracts(unittest.TestCase):
    def profile(self, name="context"):
        return json.loads((ROOT / "profiles" / (name + ".json")).read_text(encoding="utf-8"))

    def test_all_clients_render_all_profiles_without_reading_secret_values(self):
        with patch.dict(os.environ, {"CLICKUP_API_KEY": "do-not-export-this-secret"}):
            for client in CONFIG_CLIENTS:
                for profile in ("remote-only", "local-helper", "default", "official", "context", "rest"):
                    text = render_config(client, self.profile(profile))
                    self.assertNotIn("do-not-export-this-secret", text)
                    data = tomllib.loads(text) if client == "codex" else json.loads(text)
                    key = {"codex": "mcp_servers", "vscode": "servers", "kilo": "mcp"}.get(client, "mcpServers")
                    if profile in ("remote-only", "official"):
                        self.assertEqual(set(data[key]), {"clickup_official"})
                        self.assertNotIn("command", data[key]["clickup_official"])
                        self.assertEqual(data[key]["clickup_official"]["url"], "https://mcp.clickup.com/mcp")
                    else:
                        self.assertIn("clickup_work", data[key])
                        self.assertIn("github", data[key])

    def test_root_and_plugin_defaults_resolve_only_hosted_clickup(self):
        plugin = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        for path in (ROOT / plugin["mcpServers"], ROOT / "mcp.json"):
            config = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
            self.assertEqual(set(config), {"clickup_official"})
            self.assertEqual(config["clickup_official"]["url"], "https://mcp.clickup.com/mcp")
            self.assertNotIn("command", config["clickup_official"])
        rendered = subprocess.check_output([sys.executable, str(ROOT / "scripts/configure.py"),
                                            "--client", "codex"], text=True)
        self.assertEqual(set(tomllib.loads(rendered)["mcp_servers"]), {"clickup_official"})

    def test_vscode_uses_servers_and_vscode_environment_references(self):
        data = json.loads(render_config("vscode", self.profile()))
        self.assertNotIn("mcpServers", data)
        server = data["servers"]["clickup_context"]
        self.assertEqual(server["type"], "stdio")
        self.assertEqual(server["env"]["CLICKUP_API_KEY"], "${env:CLICKUP_API_KEY}")

    def test_kilo_uses_local_argv_remote_and_environment(self):
        data = json.loads(render_config("kilo", self.profile()))["mcp"]
        self.assertEqual(data["clickup_work"]["command"], ["cu-work", "mcp"])
        self.assertEqual(data["clickup_work"]["type"], "local")
        self.assertEqual(data["github"]["type"], "remote")
        server = data["clickup_context"]
        self.assertNotIn("args", server)
        self.assertEqual(server["environment"]["CLICKUP_API_KEY"], "{env:CLICKUP_API_KEY}")

    def test_copilot_and_posit_are_distinct_from_vscode_and_kilo(self):
        copilot = json.loads(render_config("copilot", self.profile("local-helper")))["mcpServers"]
        self.assertEqual(copilot["clickup_work"]["type"], "local")
        self.assertEqual(copilot["clickup_work"]["command"], "cu-work")
        self.assertEqual(copilot["clickup_work"]["tools"], ["*"])
        posit = json.loads(render_config("posit", self.profile("official")))["mcpServers"]
        self.assertNotIn("clickup_work", posit)
        self.assertEqual(posit["clickup_official"]["auth"], "oauth")

    def test_input_remains_canonical_and_command_paths_are_not_shell_split(self):
        config = self.profile()
        original = copy.deepcopy(config)
        config["mcpServers"]["clickup_work"]["command"] = "/Applications/Team Tools/cu-work"
        for client in CONFIG_CLIENTS:
            rendered = render_config(client, config)
            self.assertIn("/Applications/Team Tools/cu-work", rendered)
        self.assertEqual(config["mcpServers"]["clickup_context"], original["mcpServers"]["clickup_context"])

    def test_user_and_project_skill_locations(self):
        home = Path(tempfile.gettempdir()) / "isolated-home"
        project = Path(tempfile.gettempdir()) / "isolated-project"
        self.assertEqual(skill_directory("copilot", home=home), home / ".copilot/skills")
        self.assertEqual(skill_directory("copilot", project_dir=project), project.resolve() / ".github/skills")
        self.assertEqual(skill_directory("kilo", project_dir=project), project.resolve() / ".kilo/skills")
        self.assertEqual(skill_directory("claude", home=home), home / ".claude/skills")


class PortableSkills(unittest.TestCase):
    def test_same_bundle_in_both_clients_and_an_unlisted_agent(self):
        manifest = json.loads((ROOT / "skills/MANIFEST.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            custom = home / "another agent" / "skills"
            command = [sys.executable, str(ROOT / "scripts/install_skills.py"), "--destination", str(custom)]
            for flags in ([], ["--update"]):
                subprocess.run(command + flags, check=True, capture_output=True)
            paths = [custom]
            for client in ("codex", "claude"):
                folder = skill_directory(client, home=home)
                installer.install(folder)
                paths.append(folder)
            for folder in paths:
                self.assertEqual({p.name for p in folder.iterdir()}, set(manifest["skills"]))
                for name, files in manifest["skills"].items():
                    for relative, expected in {**files, "LICENSE": manifest["license"]["sha256"]}.items():
                        path = folder / name / relative
                        self.assertFalse(path.is_symlink())
                        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected, str(path))
            self.assertEqual(list(custom.parent.iterdir()), [custom])

    def test_explicit_folder_never_overrides_a_project_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "other"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/install_skills.py"),
                                     "--destination", str(dest), "--scope", "project", "--project-dir", temp],
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(dest.exists())


class InstallerBehavior(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "plugin"
        for name in ("alpha", "beta"):
            folder = self.source / "skills" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text("Skill " + name, encoding="utf-8")
        (self.source / "LICENSE").write_text("MIT notice", encoding="utf-8")
        self.dest = self.root / "installed"
        self.patcher = patch.object(installer, "ROOT", self.source)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.tmp.cleanup()

    def test_copy_install_is_repeatable_and_carries_license(self):
        installer.install(self.dest)
        installer.install(self.dest)
        self.assertFalse((self.dest / "alpha").is_symlink())
        self.assertEqual((self.dest / "alpha/LICENSE").read_text(encoding="utf-8"), "MIT notice")

    def test_collision_preflight_prevents_partial_installation(self):
        conflict = self.dest / "beta"
        conflict.mkdir(parents=True)
        (conflict / "SKILL.md").write_text("User's existing skill", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Refusing"):
            installer.install(self.dest)
        self.assertFalse((self.dest / "alpha").exists())

    def test_update_only_managed_unmodified_copies(self):
        installer.install(self.dest)
        (self.source / "skills/alpha/SKILL.md").write_text("Updated source", encoding="utf-8")
        installer.install(self.dest, update=True)
        self.assertEqual((self.dest / "alpha/SKILL.md").read_text(encoding="utf-8"), "Updated source")
        (self.dest / "alpha/SKILL.md").write_text("Local customization", encoding="utf-8")
        (self.source / "skills/alpha/SKILL.md").write_text("Another update", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "locally modified"):
            installer.install(self.dest, update=True)
        self.assertEqual((self.dest / "alpha/SKILL.md").read_text(encoding="utf-8"), "Local customization")

    def test_project_scope_requires_explicit_target(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/install_skills.py"), "--client", "copilot", "--scope", "project"],
                                capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires --project-dir", result.stderr)


if __name__ == "__main__":
    unittest.main()
