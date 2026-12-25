#!/usr/bin/env python3
"""Static schema & regression guard for Home Assistant YAML configs & local scripts.

Catches silent HA startup disables and recurring fleet regression classes:
- Duplicate YAML mapping keys
- Mis-indented ``default:`` placed inside a ``choose[i]`` branch item
- Duplicate automation IDs
- Invalid state triggers combining ``from`` and ``not_from``
- Restart/reconnect false-trigger risk: state triggers with ``to:`` missing ``from``/``not_from``
- Missing referenced ``script.<name>`` or dead ``automation.<id>`` references
- Unguarded ``strptime(a, b)`` calls without a 3rd default argument in templates
- UTF-8 BOM or Python syntax errors in ``scripts/*.py``
"""

from __future__ import annotations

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
_SCRIPT_REF_RE = re.compile(r"\bscript\.([a-z0-9_]+)\b")
_SCRIPT_BUILTINS = {"turn_on", "turn_off", "reload", "toggle"}
_STRPTIME_START_RE = re.compile(r"strptime\s*\(")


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

    if "choose" in node:
        branches = node.get("choose")
        if isinstance(branches, list):
            for idx, branch in enumerate(branches):
                if isinstance(branch, dict):
                    bad = set(branch.keys()) - VALID_CHOOSE_ITEM_KEYS
                    if bad:
                        errors.append(
                            f"{ctx}.choose[{idx}]: invalid key(s) {sorted(bad)} "
                            "(check indentation of 'default:'!)"
                        )
                    _walk_actions(
                        branch.get("sequence"), f"{ctx}.choose[{idx}].sequence", errors
                    )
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
        plat = trig.get("trigger") or trig.get("platform")
        if plat != "state":
            continue
        has_from = "from" in trig and trig["from"] is not None
        has_not_from = "not_from" in trig and trig["not_from"] is not None
        has_to = "to" in trig and trig["to"] is not None
        if has_from and has_not_from:
            errors.append(
                f"automation[{label}].triggers[{idx}]: invalid HA schema "
                "(cannot combine 'from' and 'not_from')"
            )
        elif has_to and not has_from and not has_not_from:
            errors.append(
                f"automation[{label}].triggers[{idx}]: state trigger with 'to' "
                "must define 'from' or 'not_from: [unavailable, unknown]' to prevent "
                "restart/reconnect false triggers"
            )


def _count_top_level_args(text: str, start_idx: int) -> tuple[int, str]:
    depth = 1
    in_quote: str | None = None
    commas = 0
    idx = start_idx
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
                errors.append(
                    f"{label}: unguarded strptime({args_str.strip()}) missing 3rd default argument"
                )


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


def validate_repo(root: Path) -> list[str]:
    errors: list[str] = []
    parsed: dict[str, Any] = {}

    for name in ("configuration.yaml", "scripts.yaml", "automations.yaml"):
        path = root / name
        if not path.exists():
            continue
        try:
            raw_text = path.read_text(encoding="utf-8")
            if name == "configuration.yaml":
                # Public backup redacts IPs as unquoted [REDACTED_IP]/24 which YAML reads as a flow list.
                raw_text = raw_text.replace("[REDACTED_IP]/24", '"[REDACTED_IP]/24"')
            parsed[name] = yaml.load(raw_text, Loader=_HASafeLoader)
        except Exception as exc:
            errors.append(f"{name}: YAML error: {exc}")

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
                _check_triggers(auto, label, errors)
                _walk_actions(
                    auto.get("actions") or auto.get("action"),
                    f"automation[{label}].actions",
                    errors,
                )
                _check_templates(auto, f"automation[{label}]", errors)
                if defined_scripts:
                    for text in _iter_strings(auto):
                        for m in _SCRIPT_REF_RE.finditer(text):
                            sname = m.group(1)
                            if sname not in defined_scripts and sname not in _SCRIPT_BUILTINS:
                                errors.append(
                                    f"automation[{label}]: references unknown script.{sname}"
                                )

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
    # Guard against dead packages/scripts_*.yaml drift and removed legacy entities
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
        data = yaml.load(auto_path.read_text(encoding="utf-8"), Loader=_HASafeLoader)
        _count_notify_stats(data, stats)
    print(
        "OK: configuration.yaml, scripts.yaml, automations.yaml & scripts/*.py passed all schema & regression guards. "
        f"(notify_hermes_smart: {stats['total']} total, tag={stats['with_tag']}, "
        f"explicit_category={stats['with_category']}, buttons={stats['with_buttons']}, "
        f"explicit_url={stats['with_url']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
