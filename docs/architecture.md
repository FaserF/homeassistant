# Architecture

Overview of how the live Home Assistant instance, GitHub repository, backup agents, and secret stores interact.

```mermaid
flowchart LR
    HA["Home Assistant Core"] -->|masked config push| Sentinel["HA Sentinel"]
    Sentinel <-->|bidirectional auto-sync| GH["FaserF/homeassistant (main)"]
    HABackup["HA Backup Manager"] -->|config-only BackupAgent| Sentinel
    HABackup -->|encrypted full backups| Rclone["Rclone / Google Drive"]
    HA -->|runtime secrets| Infisical["Infisical / secrets.yaml"]
    GH -->|push / daily cron| CI["HA Config Check (beta)"]
    GH -->|config push| DocsSync["Sync HA Docs (zero-LLM)"]
```

## Components

- **Single Sync Owner (`ha_sentinel`)**: All bidirectional Git config synchronization runs exclusively inside **HA Sentinel** (`backup_pull_mode: auto`, `backup_auto_push: true`, `backup_auto_reload: true`). Legacy SSH add-on startup scripts (`gitpush.sh`) have been removed.
- **Config-Only `BackupAgent`**: HA Sentinel registers `HA Sentinel (Config Only)` in **Settings → System → Backups**. When invoked manually or by scheduled backups, it drains/ignores binary archive streams (`.storage`, DB, add-ons, media) and executes a masked bidirectional config sync instead. Retention deletion is a clean no-op because Git history is immutable.
- **Live Storage Dashboards**: UI storage files (`.storage/lovelace.*`) remain gitignored and are protected by encrypted HA/Rclone full backups.
- **Runtime Secrets**: Production tokens live in `secrets.yaml` and Infisical (`scripts/infisical_run.py`). They are never committed to Git or mirrored to GitHub.

[← Back to Docs Hub](index.md)
