# Scripts & Helpers Catalog

This page is automatically kept up to date by the zero-LLM **Sync HA Docs** workflow whenever `scripts.yaml`, `scripts/*.py`, or `configuration.yaml` changes.

<!-- ha-docs:auto-start -->
**HA scripts:** `28` · **Python helpers:** `6` · **Shell commands:** `3`

### Python Helpers (`scripts/*.py`)

| File | Summary |
| :--- | :--- |
| `check_tahoma_exec.py` | Check Somfy Overkiz cloud for recent non-HA executions targeting shutters. |
| `govee_wallpaper_sync.py` | Hybrid Govee H6199 RGBIC segment sync for tv_screensaver_wallpaper webhook. |
| `infisical_run.py` | Load runtime secrets from Infisical JSON (or secrets.yaml) and run a local script. |
| `jellyfin_ai_recommender.py` | Autonomous Jellyfin AI Recommender. |
| `paperless_ai_enrich.py` | Paperless post-consumption AI enrichment helper powered by OmniRoute. |
| `validate_automations.py` | Static schema & regression guard for Home Assistant YAML configs & local scripts. |

### `shell_command` Entries

- `shell_command.check_tahoma_external_exec`
- `shell_command.sync_govee_wallpaper_segments`
- `shell_command.update_jellyfin_ai_recommendations`

### Home Assistant Scripts (`scripts.yaml`)

| Entity | Alias | Mode |
| :--- | :--- | :---: |
| `script.announce_google_home_smart` | Google Home Smart Announcement | `queued` |
| `script.apply_smart_lighting_context` | Smart Lighting: Unified Personalized Context Engine | `queued` |
| `script.automation_failure_alert` | Automation Failure Alert | `parallel` |
| `script.ax3600_led_notify` | AX3600 Benachrichtigungs-LEDs (Wohnzimmer unter TV) | `restart` |
| `script.close_bedroom_covers` | Schlafzimmer Rollläden schließen | `single` |
| `script.execute_night_shutdown` | Nacht-Abschaltung ausführen | `single` |
| `script.fabian_pc_graceful_power` | Fabian PC Graceful Sleep / Shutdown & Safe Power Cut | `single` |
| `script.fabians_handy_suchen` | Handy suchen | `single` |
| `script.fabians_ipad_suchen` | iPad suchen | `single` |
| `script.ha_sip_voip_call` | HA-SIP: VoIP Assistant Aktion | `parallel` |
| `script.hermes_voice_dispatch` | Hermes Voice Dispatch (Google Home) | `queued` |
| `script.james_bad_saugen` | James: Bad saugen | `single` |
| `script.james_kuche_saugen` | James: Küche saugen | `single` |
| `script.james_schlafzimmer_saugen` | James: Schlafzimmer saugen | `single` |
| `script.james_wohnzimmer_saugen` | James: Wohnzimmer saugen | `single` |
| `script.kitchen_done_tv_pause_and_announce` | Küche/Haushalt: Raum-TV pausieren & gezielt ansagen | `queued` |
| `script.led_stehlampe_pulse` | LED Stehlampe: Temporärer Farb-Impuls mit Szenen-Restore | `restart` |
| `script.notify_agy_fleet` | Antigravity: Einheitliche Flotten-Benachrichtigung (Pixel + Telegram) | `parallel` |
| `script.notify_ambient_hud` | Ambient HUD Notify (Android TV, GamaKay TFT & Nintendo Switch) | `parallel` |
| `script.notify_hermes_poll` | Hermes Telegram Poll | `parallel` |
| `script.notify_hermes_smart` | Hermes Telegram Smart Notify (+ OmniRoute AI & Pixel Action Push) | `parallel` |
| `script.notify_whatsapp_alias` | WhatsApp Group & Contact Alias Notify (OmniRoute AI + Fallback) | `parallel` |
| `script.omniroute_smart_text` | OmniRoute AI: Smart Text Generator (with Fallback) | `parallel` |
| `script.play_doorbell_chime` | Play Modern Doorbell Chime (Google Home) | `queued` |
| `script.resolve_telegram_sender` | Telegram: Absender auflösen (Owner & Name) | `parallel` |
| `script.smart_urgent_alert` | Unified Alert: Smart Doorbell & Call Router | `parallel` |
| `script.smart_urgent_alert_end` | Unified Alert: Dismiss HUD & Resume Music | `parallel` |
| `script.turn_off_tv_clean` | TV sauber ausschalten | `parallel` |
<!-- ha-docs:auto-end -->

[← Back to Docs Hub](index.md)
