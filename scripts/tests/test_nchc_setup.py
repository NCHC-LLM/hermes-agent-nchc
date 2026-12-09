"""Offline regression checks for the NCHC source installer.

Run: venv/bin/python -m unittest discover -s scripts/tests -p test_nchc_setup.py
"""

from contextlib import redirect_stdout
import importlib.util
import io
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("configure_nchc", ROOT / "scripts/configure_nchc.py")
configure_nchc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(configure_nchc)


class ConfigureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        (self.repo / ".env.example").write_text("# blank template\nNCHC_API_KEY=\n")
        self.home = self.root / "profile"
        self.environ = patch.dict(os.environ, {}, clear=True)
        self.environ.start()
        self.addCleanup(self.environ.stop)

    def run_setup(self, **kwargs):
        output = io.StringIO()
        with redirect_stdout(output):
            result = configure_nchc.configure(self.repo, self.home, **kwargs)
        return result, output.getvalue()

    def test_fresh_install_seeds_nchc_and_private_blank_env(self):
        result, output = self.run_setup(interactive=False)
        self.assertTrue(result["nchc_active"])
        self.assertFalse(result["has_key"])
        self.assertIn("Add NCHC_API_KEY", output)
        self.assertIn("provider: nchc", (self.home / "config.yaml").read_text())
        for name in [".env", "config.yaml"]:
            self.assertEqual(stat.S_IMODE((self.home / name).stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.home.stat().st_mode), 0o700)

    def test_shell_key_is_saved_without_printing_any_fragment(self):
        key = "SensitivePrefix_" + "private-value" + "_SecretSuffix"
        os.environ["NCHC_API_KEY"] = key
        result, output = self.run_setup(interactive=False)
        self.assertTrue(result["has_key"])
        self.assertEqual(dotenv_values(self.home / ".env")["NCHC_API_KEY"], key)
        for fragment in [key, key[:6], key[-4:]]:
            self.assertNotIn(fragment, output)

    def test_quoted_repo_key_handles_shell_metacharacters(self):
        key = "private|value&with$dollars='quote'"
        (self.repo / ".env").write_text('export NCHC_API_KEY="' + key + '"\n')
        self.run_setup(interactive=False)
        self.assertEqual(dotenv_values(self.home / ".env", interpolate=False)["NCHC_API_KEY"], key)
        self.assertEqual(stat.S_IMODE((self.repo / ".env").stat().st_mode), 0o600)

    def test_blank_source_never_erases_existing_key_or_other_variables(self):
        self.home.mkdir()
        (self.home / ".env").write_text("# keep this\nNCHC_API_KEY='existing-personal-value'\nOTHER_SETTING=retained\n")
        (self.repo / ".env").write_text("NCHC_API_KEY=\n")
        self.run_setup(interactive=False)
        values = dotenv_values(self.home / ".env")
        self.assertEqual(values["NCHC_API_KEY"], "existing-personal-value")
        self.assertEqual(values["OTHER_SETTING"], "retained")
        self.assertIn("# keep this", (self.home / ".env").read_text())

    def test_placeholder_is_not_a_real_key(self):
        (self.repo / ".env").write_text("NCHC_API_KEY=your-nchc-api-key-here\n")
        result, _ = self.run_setup(interactive=False)
        self.assertFalse(result["has_key"])

    def test_explicit_repo_key_updates_runtime_key_on_rerun(self):
        self.run_setup(interactive=False)
        (self.repo / ".env").write_text("NCHC_API_KEY=updated-personal-value\n")
        result, _ = self.run_setup(interactive=False)
        self.assertFalse(result["created_config"])
        self.assertEqual(dotenv_values(self.home / ".env")["NCHC_API_KEY"], "updated-personal-value")

    def test_shell_key_has_priority(self):
        os.environ["NCHC_API_KEY"] = "shell-personal-value"
        (self.repo / ".env").write_text("NCHC_API_KEY=repo-personal-value\n")
        self.run_setup(interactive=False)
        self.assertEqual(dotenv_values(self.home / ".env")["NCHC_API_KEY"], "shell-personal-value")

    def test_existing_provider_configuration_is_not_replaced(self):
        self.home.mkdir()
        original = "# custom profile\nmodel:\n  provider: openrouter\n  default: existing-model\n"
        (self.home / "config.yaml").write_text(original)
        with patch.object(configure_nchc, "prompt_key") as prompt:
            result, _ = self.run_setup(interactive=True)
        prompt.assert_not_called()
        self.assertFalse(result["nchc_active"])
        self.assertEqual((self.home / "config.yaml").read_text(), original)

    def test_non_interactive_never_prompts(self):
        with patch.object(configure_nchc, "prompt_key") as prompt:
            self.run_setup(interactive=False)
        prompt.assert_not_called()

    def test_interactive_missing_key_uses_private_prompt(self):
        with patch.object(configure_nchc, "prompt_key", return_value="prompted-personal-value") as prompt:
            result, output = self.run_setup(interactive=True)
        prompt.assert_called_once_with()
        self.assertTrue(result["has_key"])
        self.assertNotIn("prompted-personal-value", output)

    def test_newline_in_key_is_rejected(self):
        os.environ["NCHC_API_KEY"] = "first-line\nUNEXPECTED_SETTING=other"
        with self.assertRaises(ValueError):
            self.run_setup(interactive=False)

    def test_invalid_config_shape_is_reported_without_replacing_it(self):
        self.home.mkdir()
        (self.home / "config.yaml").write_text("- an invalid top-level list\n")
        with self.assertRaises(ValueError):
            self.run_setup(interactive=False)
        self.assertEqual((self.home / "config.yaml").read_text(), "- an invalid top-level list\n")


class DiagnosticTests(unittest.TestCase):
    def load_module(self):
        spec = importlib.util.spec_from_file_location("nchc_diagnostic", ROOT / "scripts/test_nchc_api.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_server_echo_cannot_print_the_key(self):
        module = self.load_module()
        key = "SensitivePrefix_" + "diagnostic-value" + "_SecretSuffix"
        output = io.StringIO()
        with patch.object(module, "load_dotenv_value", return_value=key), patch.object(
            module, "request", return_value=(401, 'server echoed ' + key)
        ), redirect_stdout(output):
            result = module.main()
        self.assertEqual(result, 1)
        for fragment in [key, key[:6], key[-4:]]:
            self.assertNotIn(fragment, output.getvalue())

    def test_custom_runtime_home_is_checked_before_repo(self):
        module = self.load_module()
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "runtime"
            repo = Path(directory) / "source"
            runtime.mkdir()
            repo.mkdir()
            (runtime / ".env").write_text("NCHC_API_KEY=runtime-personal-value\n")
            (repo / ".env").write_text("NCHC_API_KEY=stale-repo-value\n")
            with patch.dict(os.environ, {"HERMES_HOME": str(runtime)}, clear=True), patch.object(module, "REPO_ROOT", repo):
                self.assertEqual(module.load_dotenv_value("NCHC_API_KEY"), "runtime-personal-value")


class InstallerTests(unittest.TestCase):
    def test_piped_installer_clones_only_current_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            fixture = base / "fixture"
            fixture.mkdir()
            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(fixture), "-c", "user.name=Installer Test", "-c",
                     "user.email=installer@example.invalid", "-c", "commit.gpgsign=false", *args],
                    check=True, capture_output=True, text=True,
                )
            git("init", "--initial-branch=main")
            (fixture / "setup-hermes.sh").write_text('printf "%s\\n" "$@" > "$NCHC_TEST_RECORD"\n')
            git("add", "setup-hermes.sh")
            git("commit", "-m", "First fixture revision")
            (fixture / "revision").write_text("second")
            git("add", "revision")
            git("commit", "-m", "Second fixture revision")
            record = base / "arguments"
            home = base / "home"
            home.mkdir()
            env = {**os.environ, "HOME": str(home), "NCHC_REPO_URL": fixture.as_uri(),
                   "NCHC_TEST_RECORD": str(record), "GIT_CONFIG_GLOBAL": os.devnull}
            env.pop("HERMES_HOME", None)
            result = subprocess.run(
                ["bash", "-s", "--", "--non-interactive"], input=(ROOT / "install.sh").read_text(),
                cwd=base, env=env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(record.read_text().splitlines(), ["--non-interactive"])
            checkout = home / ".hermes/hermes-agent-nchc"
            count = subprocess.check_output(["git", "-C", str(checkout), "rev-list", "--count", "HEAD"], text=True)
            self.assertEqual(count.strip(), "1")

    def test_help_is_available_without_installing(self):
        for script in ["install.sh", "setup-hermes.sh"]:
            result = subprocess.run(["bash", str(ROOT / script), "--help"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--all", result.stdout)
            self.assertIn("--non-interactive", result.stdout)

    def test_options_are_forwarded_to_existing_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "checkout with spaces"
            target.mkdir()
            (target / ".git").mkdir()
            (target / "setup-hermes.sh").write_text('printf "%s\\n" "$@" > "$NCHC_TEST_RECORD"\n')
            record = Path(directory) / "arguments"
            result = subprocess.run(
                ["bash", str(ROOT / "install.sh"), "--dir", str(target), "--all", "--non-interactive"],
                env={**os.environ, "NCHC_TEST_RECORD": str(record)}, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(record.read_text().splitlines(), ["--all", "--non-interactive"])

    def test_unrelated_existing_directory_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "my-file"
            original.write_text("keep")
            result = subprocess.run(["bash", str(ROOT / "install.sh"), "--dir", directory], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(original.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
