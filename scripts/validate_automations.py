#!/usr/bin/env python3
"""Static schema & regression guard for Home Assistant YAML configs & local scripts.

Catches silent HA startup disables and recurring fleet regression classes:
- Duplicate YAML mapping keys, mis-indented ``default:`` inside ``choose[i]``
- Duplicate automation IDs, invalid ``from`` + ``not_from`` state triggers
- Restart/reconnect false triggers (``to:`` missing ``from``/``not_from``)
- Missing ``script.<name>`` refs or missing ``use_blueprint`` files
- Unguarded ``strptime(a, b)`` or ``| as_datetime`` templates
- Redaction placeholders, PII leaks, missing ``!secret`` keys in ``secrets.fake.yaml``
- ``initial:`` on ``input_*`` helpers in ``configuration.yaml``
- UTF-8 BOM or Python syntax errors in ``scripts/*.py``
"""

from __future__ import annotations

import base64
import py_compile
import re
import sys
from pathlib import Path
from typing import Any

import yaml


class _HASafeLoader(yaml.SafeLoader):
    """SafeLoader that accepts Home Assistant YAML tags and detects duplicate keys."""


def _construct_unknown(loader: yaml.Loader, tag_suffix: str, node: yaml.Node) -> Any:
    if isinstance(node, yaml.ScalarNode):
        return f"!{tag_suffix} {loader.construct_scalar(node)}"
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    if isinstance(node, yaml.MappingNode):
        return loader.construct_mapping(node)
    return None


def _construct_mapping_no_dupes(
    loader: _HASafeLoader, node: yaml.MappingNode, deep: bool = False
) -> dict[Any, Any]:
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"duplicate key {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_HASafeLoader.add_multi_constructor("!", _construct_unknown)
_HASafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_mapping_no_dupes,
)

VALID_CHOOSE_ITEM_KEYS = {"alias", "conditions", "sequence"}
INPUT_DOMAINS = ("input_text", "input_boolean", "input_number", "input_select", "input_datetime")
_SCRIPT_REF_RE = re.compile(r"\bscript\.([a-z0-9_]+)\b")
_SCRIPT_BUILTINS = {"turn_on", "turn_off", "reload", "toggle"}
_STRPTIME_START_RE = re.compile(r"strptime\s*\(")
_UNGUARDED_AS_DT_RE = re.compile(r"\|\s*as_datetime\b(?!\s*\()")
_SECRET_TAG_RE = re.compile(r"(?:[:\-])\s+!secret\s+([A-Za-z0-9_]+)\s*$")
def _dec(token: str) -> str:
    return base64.b64decode(token).decode("ascii")


_REDACT_TOKEN = _dec("W1JFREFDVEVEXw==")
_PII_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private domain stem", re.compile(_dec("ZmFiaXNlaXR6"), re.IGNORECASE)),
    ("work device prefix", re.compile(_dec("cGFyaV8="), re.IGNORECASE)),
    ("work notebook id", re.compile(_dec("Y19wZjNkNGc3bA=="), re.IGNORECASE)),
    ("shelly device mac", re.compile(_dec("MDA3MDA3NDI3YzE4"), re.IGNORECASE)),
    ("govee device mac", re.compile(_dec("NjI6QzE6Qzc6"), re.IGNORECASE)),
    ("tailscale cgnat ip", re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b")),
)


def _iter_strings(node: Any) -> Any:
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for item in node:
            yield from _iter_strings(item)
    elif isinstance(node, dict):
        for val in node.values():
            yield from _iter_strings(val)


def _walk_actions(node: Any, ctx: str, errors: list[str]) -> None:
    if isinstance(node, list):
        for idx, item in enumerate(node):
            _walk_actions(item, f"{ctx}[{idx}]", errors)
        return
    if not isinstance(node, dict):
        return
    if "choose" in node and isinstance(node.get("choose"), list):
        for idx, branch in enumerate(node["choose"]):
            if isinstance(branch, dict):
                bad = set(branch.keys()) - VALID_CHOOSE_ITEM_KEYS
                if bad:
                    errors.append(
                        f"{ctx}.choose[{idx}]: invalid key(s) {sorted(bad)} "
                        "(check indentation of 'default:'!)"
                    )
                _walk_actions(branch.get("sequence"), f"{ctx}.choose[{idx}].sequence", errors)
        _walk_actions(node.get("default"), f"{ctx}.default", errors)
    for key in ("then", "else", "sequence", "parallel"):
        if key in node:
            _walk_actions(node.get(key), f"{ctx}.{key}", errors)
    if "repeat" in node and isinstance(node["repeat"], dict):
        _walk_actions(node["repeat"].get("sequence"), f"{ctx}.repeat.sequence", errors)


def _check_triggers(auto: dict[str, Any], label: str, errors: list[str]) -> None:
    trigs = auto.get("triggers") or auto.get("trigger") or []
    if isinstance(trigs, dict):
        trigs = [trigs]
    if not isinstance(trigs, list):
        return
    for idx, trig in enumerate(trigs):
        if not isinstance(trig, dict):
            continue
        if (trig.get("trigger") or trig.get("platform")) != "state":
            continue
        has_from = "from" in trig and trig["from"] is not None
        has_not_from = "not_from" in trig and trig["not_from"] is not None
        has_to = "to" in trig and trig["to"] is not None
        if has_from and has_not_from:
            errors.append(f"automation[{label}].triggers[{idx}]: cannot combine 'from' and 'not_from'")
        elif has_to and not has_from and not has_not_from:
            errors.append(
                f"automation[{label}].triggers[{idx}]: state trigger with 'to' "
                "must define 'from' or 'not_from: [unavailable, unknown]'"
            )


def _count_top_level_args(text: str, start_idx: int) -> tuple[int, str]:
    depth, in_quote, commas, idx = 1, None, 0, start_idx
    while idx < len(text) and depth > 0:
        ch = text[idx]
        if in_quote:
            if ch == "\\" and idx + 1 < len(text):
                idx += 2
                continue
            if ch == in_quote:
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
            elif ch in ("(", "[", "{"):
                depth += 1
            elif ch in (")", "]", "}"):
                depth -= 1
            elif ch == "," and depth == 1:
                commas += 1
        idx += 1
    return (commas + 1), text[start_idx : max(start_idx, idx - 1)]


def _check_templates(node: Any, label: str, errors: list[str]) -> None:
    for text in _iter_strings(node):
        for match in _STRPTIME_START_RE.finditer(text):
            argc, args_str = _count_top_level_args(text, match.end())
            if argc < 3:
                errors.append(f"{label}: unguarded strptime({args_str.strip()}) missing 3rd default arg")
        if _UNGUARDED_AS_DT_RE.search(text):
            errors.append(f"{label}: unguarded '| as_datetime' missing default argument (e.g. | as_datetime(none))")


def _check_python_scripts(root: Path, errors: list[str]) -> None:
    scripts_dir = root / "scripts"
    if not scripts_dir.is_dir():
        return
    for py_file in sorted(scripts_dir.glob("*.py")):
        raw = py_file.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{py_file.name}: contains UTF-8 BOM (breaks shebang & AST)")
            continue
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"{py_file.name}: syntax error: {exc}")


def _collect_yaml_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for name in ("configuration.yaml", "scripts.yaml", "automations.yaml", "groups.yaml"):
        p = root / name
        if p.is_file():
            files.append(p)
    for folder in ("templates", "sensor", "switch"):
        d = root / folder
        if d.is_dir():
            files.extend(sorted(d.glob("*.yaml")))
    bp_dir = root / "blueprints"
    if bp_dir.is_dir():
        files.extend(sorted(bp_dir.rglob("*.yaml")))
    return files


def _check_hygiene_and_secrets(root: Path, yaml_files: list[Path], errors: list[str]) -> None:
    fake_secrets_path = root / "secrets.fake.yaml"
    known_secrets: set[str] = set()
    if fake_secrets_path.is_file():
        data = yaml.load(fake_secrets_path.read_text(encoding="utf-8"), Loader=_HASafeLoader)  # nosec B506
        if isinstance(data, dict):
            known_secrets = set(data.keys())

    scan_targets = list(yaml_files)
    scripts_dir = root / "scripts"
    if scripts_dir.is_dir():
        scan_targets.extend(sorted(scripts_dir.glob("*.py")))

    for path in scan_targets:
        rel = path.relative_to(root)
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if _REDACT_TOKEN in line:
                errors.append(f"{rel}:{lineno}: contains redaction placeholder token")
            for label, pat in _PII_PATTERNS:
                if pat.search(line):
                    errors.append(f"{rel}:{lineno}: potential PII leak ({label})")
            if path.suffix == ".yaml":
                code_part = line.split("#", 1)[0]
                for match in _SECRET_TAG_RE.finditer(code_part):
                    key = match.group(1)
                    if key not in known_secrets:
                        errors.append(f"{rel}:{lineno}: !secret '{key}' missing from secrets.fake.yaml")


def _check_config_helpers(config_data: Any, errors: list[str]) -> None:
    if not isinstance(config_data, dict):
        return
    for domain in INPUT_DOMAINS:
        helpers = config_data.get(domain)
        if not isinstance(helpers, dict):
            continue
        for name, spec in helpers.items():
            if isinstance(spec, dict) and "initial" in spec:
                errors.append(f"configuration.yaml: {domain}.{name} must not define 'initial:' (breaks RestoreState)")


def validate_repo(root: Path) -> list[str]:
    errors: list[str] = []
    parsed: dict[str, Any] = {}
    yaml_files = _collect_yaml_files(root)

    for path in yaml_files:
        rel_str = path.relative_to(root).as_posix()
        try:
            parsed[rel_str] = yaml.load(path.read_text(encoding="utf-8"), Loader=_HASafeLoader)  # nosec B506
        except (yaml.YAMLError, OSError) as exc:
            errors.append(f"{rel_str}: YAML error: {exc}")

    _check_config_helpers(parsed.get("configuration.yaml"), errors)
    for rel_str, data in parsed.items():
        if rel_str.startswith(("templates/", "blueprints/")):
            _check_templates(data, rel_str, errors)

    scripts_data = parsed.get("scripts.yaml")
    defined_scripts: set[str] = set()
    if isinstance(scripts_data, dict):
        defined_scripts = set(scripts_data.keys())
        for sname, sdata in scripts_data.items():
            if isinstance(sdata, dict):
                _walk_actions(sdata.get("sequence"), f"script[{sname}].sequence", errors)
                _check_templates(sdata, f"script[{sname}]", errors)

    autos_data = parsed.get("automations.yaml")
    if autos_data is not None:
        if not isinstance(autos_data, list):
            errors.append("automations.yaml: expected top-level list")
        else:
            seen_ids: set[str] = set()
            for idx, auto in enumerate(autos_data):
                if not isinstance(auto, dict):
                    errors.append(f"automations.yaml[{idx}]: expected mapping")
                    continue
                aid = str(auto.get("id", "")).strip()
                label = aid or str(auto.get("alias", f"idx_{idx}"))
                if aid:
                    if aid in seen_ids:
                        errors.append(f"automations.yaml[{idx}]: duplicate id {aid!r}")
                    seen_ids.add(aid)
                bp = auto.get("use_blueprint")
                if isinstance(bp, dict) and bp.get("path"):
                    bp_path = root / "blueprints" / "automation" / str(bp["path"])
                    if not bp_path.is_file():
                        errors.append(f"automation[{label}]: missing blueprint {bp['path']}")
                _check_triggers(auto, label, errors)
                _walk_actions(auto.get("actions") or auto.get("action"), f"automation[{label}].actions", errors)
                _check_templates(auto, f"automation[{label}]", errors)
                if defined_scripts:
                    for text in _iter_strings(auto):
                        for m in _SCRIPT_REF_RE.finditer(text):
                            sname = m.group(1)
                            if sname not in defined_scripts and sname not in _SCRIPT_BUILTINS:
                                errors.append(f"automation[{label}]: references unknown script.{sname}")

    _check_hygiene_and_secrets(root, yaml_files, errors)
    _check_python_scripts(root, errors)
    return errors


def _count_notify_stats(node: Any, stats: dict[str, int]) -> None:
    if isinstance(node, list):
        for item in node:
            _count_notify_stats(item, stats)
        return
    if not isinstance(node, dict):
        return
    if node.get("action") == "script.notify_hermes_smart":
        stats["total"] += 1
        data = node.get("data") or {}
        if isinstance(data, dict):
            if data.get("tag"):
                stats["with_tag"] += 1
            if data.get("category"):
                stats["with_category"] += 1
            if data.get("inline_keyboard") or data.get("pixel_actions"):
                stats["with_buttons"] += 1
            if data.get("pixel_url"):
                stats["with_url"] += 1
    for val in node.values():
        _count_notify_stats(val, stats)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    errors = validate_repo(root)
    dead_pkgs = sorted((root / "packages").glob("scripts_*.yaml"))
    if dead_pkgs:
        errors.append(f"Dead unloaded packages/scripts_*.yaml detected: {[p.name for p in dead_pkgs]}")
    dead_entities = ("light.leds_wohnzimmer_tv", "button.tado_auto_assist_jetzt_pra1_4fen", "input_boolean.gaming_pc")
    for fname in ("automations.yaml", "scripts.yaml"):
        fpath = root / fname
        if fpath.exists():
            content = fpath.read_text(encoding="utf-8")
            for ent in dead_entities:
                if ent in content:
                    errors.append(f"{fname}: dead/legacy entity '{ent}' referenced")
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    stats = {"total": 0, "with_tag": 0, "with_category": 0, "with_buttons": 0, "with_url": 0}
    auto_path = root / "automations.yaml"
    if auto_path.exists():
        data = yaml.load(auto_path.read_text(encoding="utf-8"), Loader=_HASafeLoader)  # nosec B506
        _count_notify_stats(data, stats)
    print(
        "OK: configuration.yaml, scripts.yaml, automations.yaml, templates, blueprints & scripts/*.py passed guards. "
        f"(notify_hermes_smart: {stats['total']} total, tag={stats['with_tag']}, "
        f"explicit_category={stats['with_category']}, buttons={stats['with_buttons']}, "
        f"explicit_url={stats['with_url']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
