#!/usr/bin/env python3
"""Load runtime secrets from Infisical JSON (or secrets.yaml) and run a local script."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

INFISICAL_JSON = Path("/config/.storage/infisical_runtime_secrets.json")
SECRETS_YAML = Path("/config/secrets.yaml")
DEFAULT_SCRIPTS_DIR = Path("/config/scripts")
_SAFE_KEY_RE = re.compile(r"^[A-Z0-9_]+$")

KEY_MAP: dict[str, str] = {
    "jellyfin_url": "JELLYFIN_URL",
    "jellyfin_username": "JELLYFIN_USERNAME",
    "jellyfin_password": "JELLYFIN_PASSWORD",
    "jellyfin_device_id": "JELLYFIN_DEVICE_ID",
    "omniroute_url": "OMNIROUTE_URL",
    "omniroute_api_key": "OMNIROUTE_API_KEY",
    "omniroute_model": "OMNIROUTE_MODEL",
    "govee_device": "GOVEE_DEVICE",
    "govee_sku": "GOVEE_SKU",
    "ha_local_api_token": "HA_LOCAL_API_TOKEN",
}


def _export_mapping(data: Any, env: dict[str, str]) -> None:
    if not isinstance(data, dict):
        return
    nested = data.get("secrets")
    source = nested if isinstance(nested, dict) else data
    for raw_key, raw_val in source.items():
        if not isinstance(raw_key, str) or isinstance(raw_val, (dict, list, bool)) or raw_val is None:
            continue
        mapped = KEY_MAP.get(raw_key.lower(), raw_key.upper())
        if _SAFE_KEY_RE.match(mapped) and mapped not in env:
            env[mapped] = str(raw_val)


def _load_runtime_env() -> dict[str, str]:
    env = dict(os.environ)
    if INFISICAL_JSON.is_file():
        try:
            payload = json.loads(INFISICAL_JSON.read_text(encoding="utf-8"))
            _export_mapping(payload, env)
        except (OSError, json.JSONDecodeError) as err:
            print(f"infisical_run: failed reading runtime json: {err}", file=sys.stderr)
    if SECRETS_YAML.is_file():
        try:
            payload = yaml.safe_load(SECRETS_YAML.read_text(encoding="utf-8"))
            _export_mapping(payload, env)
        except (OSError, yaml.YAMLError) as err:
            print(f"infisical_run: failed reading secrets.yaml: {err}", file=sys.stderr)
    return env


def _resolve_target(script_name: str) -> Path:
    base = DEFAULT_SCRIPTS_DIR.resolve() if DEFAULT_SCRIPTS_DIR.is_dir() else Path(__file__).resolve().parent
    candidate = (base / script_name).resolve()
    if candidate.parent != base or candidate.suffix != ".py" or not candidate.is_file():
        raise ValueError(f"invalid target script: {script_name}")
    return candidate


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"ok": False, "error": "usage: infisical_run.py <script.py> [args...]"}))
        return 2
    try:
        target = _resolve_target(sys.argv[1])
    except ValueError as err:
        print(json.dumps({"ok": False, "error": str(err)}))
        return 2
    env = _load_runtime_env()
    proc = subprocess.run([sys.executable, str(target), *sys.argv[2:]], env=env, check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
