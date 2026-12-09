#!/usr/bin/env python3
"""Configure the NCHC fork without logging credentials or replacing a provider.

Run with Hermes' venv Python, which supplies python-dotenv and PyYAML.
No network requests are made by this script.
"""

from __future__ import annotations

import argparse
import getpass
import os
from pathlib import Path
import shutil
import sys

from dotenv import dotenv_values, set_key
import yaml


DEFAULT_CONFIG = """model:
  default: Devstral-2-123B-Instruct-2512
  provider: nchc

providers:
  nchc:
    base_url: https://portal.genai.nchc.org.tw/api/v1
    key_env: NCHC_API_KEY
"""


def usable_key(value: str | None) -> bool:
    if not value or not value.strip():
        return False
    value = value.strip()
    if any(c in value for c in "\r\n\0"):
        raise ValueError("NCHC_API_KEY must be a single line.")
    return value.lower() not in {"changeme", "replace_me", "your_api_key"} and not value.lower().startswith(
        ("your-", "your_", "replace-", "replace_", "<")
    )


def read_key(path: Path) -> str:
    if not path.is_file():
        return ""
    value = dotenv_values(path, interpolate=False).get("NCHC_API_KEY")
    return value.strip() if usable_key(value) else ""


def private_touch(path: Path) -> None:
    fd = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)
    os.close(fd)
    path.chmod(0o600)


def prompt_key() -> str:
    # /dev/tty also works when this installer is piped from curl.
    try:
        with open("/dev/tty", "r+", encoding="utf-8") as tty:
            print("NCHC API key (hidden; Enter to add it later):", file=tty, flush=True)
            value = getpass.getpass(prompt="", stream=tty).strip()
    except (OSError, EOFError):
        return ""
    return value if usable_key(value) else ""


def configure(repo: Path, home: Path, *, interactive: bool = True) -> dict[str, bool]:
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    config_path = home / "config.yaml"
    created_config = False
    if not config_path.exists():
        # Exclusive creation keeps an existing profile intact on reruns.
        fd = os.open(config_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(DEFAULT_CONFIG)
        created_config = True
    config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(config, dict):
        raise ValueError("The config file must contain a YAML mapping.")
    model_config = config.get("model", {})
    active = isinstance(model_config, dict) and model_config.get("provider") == "nchc"

    env_path = home / ".env"
    if not env_path.exists():
        private_touch(env_path)
        template = repo / ".env.example"
        if template.is_file():
            shutil.copyfile(template, env_path)
    env_path.chmod(0o600)
    repo_env = repo / ".env"
    if repo_env.exists():
        repo_env.chmod(0o600)

    # An explicitly supplied shell/repo key updates an old runtime key. Blank
    # templates never erase credentials that are already configured.
    key = os.environ.get("NCHC_API_KEY", "").strip()
    if not usable_key(key):
        key = read_key(repo_env)
    if not key:
        key = read_key(env_path)
    if not key and interactive and active:
        key = prompt_key()
    if key:
        set_key(str(env_path), "NCHC_API_KEY", key, quote_mode="always", encoding="utf-8")
        env_path.chmod(0o600)

    print(f"{'Created' if created_config else 'Preserved'} configuration: {config_path}")
    print(f"Credentials file: {env_path} (owner access only)")
    if active:
        print("NCHC is the default model provider.")
        print("NCHC API key is configured." if key else f"Add NCHC_API_KEY to {env_path} before chatting.")
    else:
        print("Your existing model provider was preserved; use 'hermes model' to change it.")
    return {"nchc_active": active, "has_key": bool(key), "created_config": created_config}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--home", type=Path, default=Path(os.environ.get("HERMES_HOME", "~/.hermes")))
    parser.add_argument("--non-interactive", action="store_true")
    args = parser.parse_args(argv)
    try:
        configure(args.repo.resolve(), args.home.expanduser().resolve(), interactive=not args.non_interactive)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        # Errors can contain dotenv/YAML values. Report the error kind only.
        print(f"Could not configure NCHC ({type(exc).__name__}); check your config and file permissions.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
