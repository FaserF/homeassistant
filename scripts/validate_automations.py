#!/usr/bin/env python3
"""Static schema guard for Home Assistant YAML configs.

Catches silent HA startup disables such as:
- Duplicate YAML mapping keys
- Mis-indented ``default:`` placed inside a ``choose[i]`` branch item
- Duplicate automation IDs
"""

from __future__ import annotations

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


def _construct_mapping_no_dupes(loader: _HASafeLoader, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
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
                    _walk_actions(branch.get("sequence"), f"{ctx}.choose[{idx}].sequence", errors)
        _walk_actions(node.get("default"), f"{ctx}.default", errors)

    for key in ("then", "else", "sequence", "parallel"):
        if key in node:
            _walk_actions(node.get(key), f"{ctx}.{key}", errors)

    if "repeat" in node and isinstance(node["repeat"], dict):
        _walk_actions(node["repeat"].get("sequence"), f"{ctx}.repeat.sequence", errors)


def validate_repo(root: Path) -> list[str]:
    errors: list[str] = []
    for name in ("configuration.yaml", "scripts.yaml", "automations.yaml"):
        path = root / name
        if not path.exists():
            continue
        try:
            raw_text = path.read_text(encoding="utf-8")
            if name == "configuration.yaml":
                # Public backup redacts IPs as unquoted [REDACTED_IP]/24 which YAML reads as a flow list.
                raw_text = raw_text.replace("[REDACTED_IP]/24", '"[REDACTED_IP]/24"')
            data = yaml.load(raw_text, Loader=_HASafeLoader)
        except Exception as exc:
            errors.append(f"{name}: YAML error: {exc}")
            continue

        if name == "automations.yaml":
            if not isinstance(data, list):
                errors.append("automations.yaml: expected top-level list")
                continue
            seen_ids: set[str] = set()
            for idx, auto in enumerate(data):
                if not isinstance(auto, dict):
                    errors.append(f"automations.yaml[{idx}]: expected mapping")
                    continue
                aid = str(auto.get("id", "")).strip()
                label = aid or str(auto.get("alias", f"idx_{idx}"))
                if aid:
                    if aid in seen_ids:
                        errors.append(f"automations.yaml[{idx}]: duplicate id {aid!r}")
                    seen_ids.add(aid)
                _walk_actions(auto.get("actions") or auto.get("action"), f"automation[{label}].actions", errors)
        elif name == "scripts.yaml" and isinstance(data, dict):
            for sname, sdata in data.items():
                if isinstance(sdata, dict):
                    _walk_actions(sdata.get("sequence"), f"script[{sname}].sequence", errors)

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
        "OK: configuration.yaml, scripts.yaml, automations.yaml passed schema & duplicate-key checks. "
        f"(notify_hermes_smart: {stats['total']} total, tag={stats['with_tag']}, "
        f"explicit_category={stats['with_category']}, buttons={stats['with_buttons']}, "
        f"explicit_url={stats['with_url']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
