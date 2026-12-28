# CI & Automated Sync

All repository validation and documentation updates run **100% deterministically with zero LLM tokens**.

## HA Config Check (Latest Beta)

Workflow: [`.github/workflows/ha-config-test.yml`](../.github/workflows/ha-config-test.yml) (calls `FaserF/repo-template/.github/workflows/reusable-ha-config-test.yml@main`).

- **Matrix**: `versions: ["beta"]` — validates strictly against the latest Home Assistant beta release on push, PR, manual dispatch, and daily schedule (`0 6 * * *`).
- **Docs Skip**: `paths-ignore` skips CI runs on docs-only commits (`docs/**`, `README.md`, `AGENTS.md`, `SECURITY.md`, `.pages.yml`).
- **Redaction Dummy Substitution**: Before running the Hygiene Gate and `frenck/action-home-assistant`, CI reads [`dummy_files/redaction_dummies.json`](../dummy_files/redaction_dummies.json) and replaces `[REDACTED_*]` placeholders with syntax-safe RFC/dummy values.
- **Secrets File**: Uses [`secrets.fake.yaml`](../secrets.fake.yaml) (no real credentials).
- **Hygiene Gate**: Always executes on the first matrix entry (`beta`) to catch mojibake, invalid YAML, duplicate automation IDs, `!secret` inside `automations.yaml`, and unguarded `as_datetime`/`strptime` calls.

## Zero-LLM Docs Auto-Sync

Workflow: [`.github/workflows/sync-ha-docs.yml`](../.github/workflows/sync-ha-docs.yml) (calls `FaserF/repo-template/.github/workflows/reusable-ha-docs-sync.yml@main`).

- Triggered on pushes touching `configuration.yaml`, `automations.yaml`, `scripts.yaml`, `scripts/**`, `templates/**`, `themes/**`, or `.github/repo-config.yml`.
- Runs `render_readme.py` and `ha_config_docs.py --update-docs`.
- Commits changes as `faserf-hermes-agent[bot]` with `[skip ci]` only when `README.md` or `docs/` actually changes.

[← Back to Docs Hub](index.md)
