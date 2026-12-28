# Security & Privacy Boundary

`FaserF/homeassistant` is a **public** repository. Privacy and secret isolation are strictly enforced.

## Policy

- **No GitHub Secret Mirroring**: Real Home Assistant credentials, tokens, or `secrets.yaml` entries are **never** synced to GitHub Gists (unlisted, not encrypted) or mirrored in bulk to GitHub Repository Secrets.
- **Secret Stores**: Production secrets stay in Home Assistant's local `secrets.yaml`, **Infisical** (injected at runtime via `scripts/infisical_run.py`), and encrypted **Rclone / Google Drive** full backups.
- **Automated Redaction**: HA Sentinel enforces `backup_secret_action: redact` and a non-overridable hard denylist (`secrets.yaml`, `.storage/**`, `.cloud/**`, `*.db`, `*token*`, `*cookie*`, `SERVICE_ACCOUNT.json`).
- **CI Dummy Substitution**: GitHub Actions validates the repository solely using [`secrets.fake.yaml`](../secrets.fake.yaml) and [`dummy_files/redaction_dummies.json`](../dummy_files/redaction_dummies.json).
- **Reporting**: See [`SECURITY.md`](../SECURITY.md) for vulnerability reporting instructions.

[← Back to Docs Hub](index.md)
