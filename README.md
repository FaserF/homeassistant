<!-- readme:header-start -->
<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="https://opengraph.githubassets.com/1/FaserF/homeassistant" alt="homeassistant Banner" width="100%">
</p>
<!-- ha-marketplace:exclude-end -->

# homeassistant

<!-- ha-marketplace:exclude-start -->
[![CI](https://img.shields.io/github/actions/workflow/status/FaserF/homeassistant/ha-config-test.yml?label=CI&style=flat-square)](https://github.com/FaserF/homeassistant/actions/workflows/ha-config-test.yml)
[![Last Commit](https://img.shields.io/github/last-commit/FaserF/homeassistant?style=flat-square)](https://github.com/FaserF/homeassistant/commits)
[![License](https://img.shields.io/github/license/FaserF/homeassistant?style=flat-square)](LICENSE)
[![Documentation](https://img.shields.io/badge/docs-Documentation-blue?style=flat-square)](docs/index.md)
<!-- ha-marketplace:exclude-end -->

Personal Home Assistant configuration with HA Sentinel bidirectional sync, automated beta CI, and modular templates.

## 🧭 Quick Links

[📖 Docs](docs/index.md) · [📦 Installation](#-installation) · [🐛 Issues](https://github.com/FaserF/homeassistant/issues) · [🛡️ Security](SECURITY.md) · [🤝 Contributing](#-contributing) · [❤️ Support](#-support-this-project) · [📄 License](#-license)
<!-- readme:header-end -->

<!-- readme:docs-start -->
## 📖 Documentation

> Browse the structured documentation inside this repository at **[docs/index.md](docs/index.md)** (GitHub-Pages-ready, linked directly within GitHub).

[🏗️ Architecture](docs/architecture.md) · [🤖 Automations](docs/automations.md) · [🧰 Scripts](docs/scripts.md) · [🔄 CI & Sync](docs/ci-and-sync.md) · [🛡️ Security](docs/security.md)
<!-- readme:docs-end -->

<!-- readme:auto-start -->

## 🏗️ Overview

Personal Home Assistant configuration with HA Sentinel bidirectional sync, automated beta CI, and modular templates.

## 📊 Configuration Snapshot

| Component | Count / Target | Details |
| :--- | :---: | :--- |
| **Automations** | `109` | [Full catalog](docs/automations.md) |
| **HA Scripts** | `28` | [Scripts catalog](docs/scripts.md) |
| **Python Helpers** | `6` | `scripts/*.py` |
| **Templates** | `2` files | `44` template entities |
| **Input Helpers** | `31` | Defined in `configuration.yaml` |
| **Themes** | `5` | `themes/*.yaml` |
| **CI Target** | `beta` | Latest HA validation |

## 🤖 Top Automation Categories

| Category | Count |
| :--- | :---: |
| **Volleyball** | `7` |
| **Smart Lighting** | `6` |
| **Haushalt** | `6` |
| **System** | `5` |
| **Rolladen SSOT** | `4` |
| **Telegram** | `4` |
| **Sport** | `4` |
| **Antigravity** | `4` |
| **Finance Hub** | `4` |
| **Wohnzimmer TV** | `4` |
| **Küche** | `3` |
| **Netzwerk** | `3` |

See [docs/automations.md](docs/automations.md) for the complete generated catalog.

## 🧰 Python Scripts & Helpers

| Script | Purpose |
| :--- | :--- |
| `check_tahoma_exec.py` | Check Somfy Overkiz cloud for recent non-HA executions targeting shutters. |
| `govee_wallpaper_sync.py` | Hybrid Govee H6199 RGBIC segment sync for tv_screensaver_wallpaper webhook. |
| `infisical_run.py` | Load runtime secrets from Infisical JSON (or secrets.yaml) and run a local script. |
| `jellyfin_ai_recommender.py` | Autonomous Jellyfin AI Recommender. |
| `paperless_ai_enrich.py` | Paperless post-consumption AI enrichment helper powered by OmniRoute. |
| `validate_automations.py` | Static schema & regression guard for Home Assistant YAML configs & local scripts. |

See [docs/scripts.md](docs/scripts.md) for HA scripts and `shell_command` entries.

## 🔄 Architecture, Sync & CI

- **Validation Matrix:** Home Assistant `beta` (zero-LLM deterministic checks).
- **Redaction Dummies:** `[REDACTED_*]` tokens are substituted in CI from `dummy_files/redaction_dummies.json`.
- **Secret Boundary:** Real secrets stay outside Git (no GitHub Gist or Repo Secret mirroring).
- **Docs:** [Architecture](docs/architecture.md) · [CI & Sync](docs/ci-and-sync.md) · [Security](docs/security.md) · [Docs Hub](docs/index.md)

## 🛠️ Troubleshooting

- Inspect the **HA Config Check** workflow run logs for YAML/template validation errors.
- Open an issue at `https://github.com/FaserF/homeassistant/issues` with relevant log output.

<!-- readme:auto-end -->

<!-- readme:install-start -->
## 📦 Installation

```bash
git clone https://github.com/FaserF/homeassistant.git
cd homeassistant
```
<!-- readme:install-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>

More sponsorship options: [https://github.com/sponsors/FaserF](https://github.com/sponsors/FaserF)
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/homeassistant/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
