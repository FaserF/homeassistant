# Automations Catalog

This page is automatically kept up to date by the zero-LLM **Sync HA Docs** workflow whenever `automations.yaml` changes.

<!-- ha-docs:auto-start -->
**Total automations:** `113` across `57` categories.

| Category | Count |
| :--- | :---: |
| **Smart Lighting** | `8` |
| **Haushalt** | `7` |
| **Volleyball** | `7` |
| **System** | `5` |
| **Rolladen SSOT** | `4` |
| **Telegram** | `4` |
| **Sport** | `4` |
| **Antigravity** | `4` |
| **Finance Hub** | `4` |
| **Netzwerk** | `4` |
| **Wohnzimmer TV** | `4` |
| **Küche** | `3` |
| **Smart Covers** | `2` |
| **Smart Presence** | `2` |
| **Hermes AI** | `2` |
| **Smart Desk** | `2` |
| **Energie** | `2` |
| **Medien** | `2` |
| **Geräte** | `2` |
| **Wohnung** | `2` |
| **Soziales** | `2` |
| **Rolladen** | `2` |
| **Sync** | `1` |
| **Smart Sleep & Wake** | `1` |
| **Smart Night** | `1` |
| **Smart Home** | `1` |
| **Sicherheit** | `1` |
| **Pendeln** | `1` |
| **Pakete** | `1` |
| **Staubsauger** | `1` |
| **Smart Vacuum** | `1` |
| **Schlafzimmer** | `1` |
| **Büro** | `1` |
| **Einkaufen** | `1` |
| **Telefon** | `1` |
| **Klingel & Anruf** | `1` |
| **VoIP** | `1` |
| **Foodsharing** | `1` |
| **Wurstserver** | `1` |
| **Volleyball Training** | `1` |
| **Boulderwelt Süd** | `1` |
| **WhatsApp Bot** | `1` |
| **Komodo** | `1` |
| **Gaming & Deals** | `1` |
| **Admin & Kalender** | `1` |
| **Wetter** | `1` |
| **Klima** | `1` |
| **Infra & HA Sentinel** | `1` |
| **Küche & Wohnen** | `1` |
| **Büro & Gaming** | `1` |
| **Benachrichtigungen** | `1` |
| **Geräte & Daten** | `1` |
| **Gaming** | `1` |
| **Smart Covers & Lighting** | `1` |
| **Urlaub & Sicherheit** | `1` |
| **Urlaub** | `1` |
| **Wohnzimmer** | `1` |

| Category | Alias | Mode |
| :--- | :--- | :---: |
| Admin & Kalender | Admin & Kalender: Geburtstage (KI), Paperless, Drillisch, Foodsharing & dieLiga | `queued` |
| Antigravity | Antigravity: AX3600 LED-Hinweis automatisch zurücksetzen | `single` |
| Antigravity | Antigravity: Erster Account hat wieder Gemini-Quota (> 6h Flotten-Pause) | `single` |
| Antigravity | Antigravity: Flotten-Events, ToS/Re-Auth, Quota-Handoff & Resume | `queued` |
| Antigravity | Antigravity: Telegram Fleet-Steuerung (/agy_status, /agy_switch, /agy_refresh, /agy_resume) | `queued` |
| Benachrichtigungen | Benachrichtigungen: Pixel TG_CB Button-Bridge & Auto-Clear | `parallel` |
| Boulderwelt Süd | Boulderwelt Süd: Parkplatz Check-In & Auslastungs-Karte | `parallel` |
| Büro | Büro: Drucker ADF-Scan zu Paperless & Idle-Abschaltung | `queued` |
| Büro & Gaming | Büro & Gaming: Lautloser Kalender-Countdown auf Tastatur-HUD & Switch | `parallel` |
| Einkaufen | Einkaufen: Coupons, Einkaufsliste, Supermarkt-Deals & Chefkoch (Zone Einkaufen) | `single` |
| Energie | Energie: PV-Überschuss Manager (James Auto-Clean & Haushalts-Tipp) | `single` |
| Energie | Energie: Shelly Pro 3EM & Wohnung Leistungs-Anomalie Wächter | `single` |
| Finance Hub | Finance Hub: Bank Transaction -> Telegram (Fabian) | `queued` |
| Finance Hub | Finance Hub: Budget Alert -> Telegram (Fabian) | `single` |
| Finance Hub | Finance Hub: Pending 2FA / Re-Auth -> Telegram (Fabian) | `queued` |
| Finance Hub | Finance Hub: Weekly AI Insights Refresh | `single` |
| Foodsharing | Foodsharing: Körbe (Zorneding & MUC Ost) & Fairteiler Hub | `queued` |
| Gaming | Gaming: Nintendo Switch Wohnzimmer-Ambiente & HUD | `restart` |
| Gaming & Deals | Gaming & Deals: Gratis-Spiele, KeyForSteam & Mydealz Preisfehler | `queued` |
| Geräte | Geräte: Fabians Pixel & iPad per Klingelton finden (/lostfabian, /lostipad) | `parallel` |
| Geräte | Geräte: Pixel 10 Pro Akku niedrig (< 15%) | `single` |
| Geräte & Daten | Geräte & Daten: iPad-Akku (<15%) & GMX FreePhone 3GB-Wächter | `queued` |
| Haushalt | Haushalt: Akku-Staubsauger Steckdose nach 150 Min. aus | `single` |
| Haushalt | Haushalt: Intelligente Pflanzen-Gieß-Erinnerung (Temperatur, Snooze & Bestätigung) | `single` |
| Haushalt | Haushalt: Shisha Kohleanzünder-Timer (10 Min., Status & Sicherheit) | `queued` |
| Haushalt | Haushalt: Waschmaschine Keller (Start, Fertig-Alarm, Pixel-Push & Ausleeren) | `queued` |
| Haushalt | Haushalt: Xiaomi G20 Max Lade-Auto-Aus (4 Std.) | `single` |
| Haushalt | Haushalt: Zeitumstellung Erinnerung (Winter/Sommerzeit) | `single` |
| Haushalt | Haushalt: Zorneding Müllabfuhr-Erinnerung & Bestätigung (WhatsApp + Telegram) | `queued` |
| Hermes AI | Hermes AI: Abend-Digest (Tagesrückblick, Finanzen, Morgen-Vorschau) | `single` |
| Hermes AI | Hermes AI: Einheitliches Morgen-Briefing (Kalender, Wetter, Pendeln, Infra) | `single` |
| Infra & HA Sentinel | Infra & HA Sentinel: Flotten-, Sync-, Speicher-, WLAN- & Rückruf-Wächter | `queued` |
| Klima | Klima: Tado Auto-Assist Fenster-, Anwesenheits- & MFA-Wächter | `queued` |
| Klingel & Anruf | Klingel & Anruf: Pixel & Telegram Bestätigung (Gesehen / 15m Stumm) | `parallel` |
| Komodo | Komodo: Geplante Wartungs-Prozeduren (Gestaffelt) | `queued` |
| Küche | Küche: Airfryer-Benachrichtigung nach 60 Min. entfernen | `restart` |
| Küche | Küche: Heißluftfritteuse Assistent (Wenden, Fertig & Fehler) | `queued` |
| Küche | Küche: Reiskocher fertig (+ Warmhalten aus) | `queued` |
| Küche & Wohnen | Küche & Wohnen: Google Home Timer Cross-Room & HUD Alarm | `parallel` |
| Medien | Medien: Cast-Werbung automatisch stummschalten | `parallel` |
| Medien | Medien: Musik-Übergabe Wohnzimmer Uhr -> Fernseher | `single` |
| Netzwerk | Netzwerk: AX3600 Benachrichtigungs-LEDs Standard AUS | `single` |
| Netzwerk | Netzwerk: OpenWrt WAN & Nachbar-Fritz!Box Überwachung | `queued` |
| Netzwerk | Netzwerk: Random-MAC Device-Tracker Auto-Sync | `single` |
| Netzwerk | Netzwerk: ShieldDNS Schutz- & Verfügbarkeitswächter | `queued` |
| Pakete | Pakete: DHL, Amazon & Hermes Zustell- & Abholalarme | `queued` |
| Pendeln | Pendeln: S-Bahn S6 Zorneding <-> Starnberg Nord (Wake- & Regen-bewusst) | `queued` |
| Rolladen | Rolladen: Schlafzimmer klein sofort stoppen (Sperre) | `restart` |
| Rolladen | Rolladen: Wohnzimmer rechts (Taster) -> links synchronisieren | `restart` |
| Rolladen SSOT | Rolladen SSOT: Externe Bewegungen abfangen (4-Layer Schutz) | `parallel` |
| Rolladen SSOT | Rolladen SSOT: Schnell-Abfrage Morgen-Fenster (06:58–07:02) | `single` |
| Rolladen SSOT | Rolladen SSOT: Telegram Inline-Aktionen & Pause-Timer | `parallel` |
| Rolladen SSOT | Rolladen SSOT: Track Authorized HA Commands | `queued` |
| Schlafzimmer | Schlafzimmer: Intelligenter Xiaomi-Ventilator (Kälte-Stopp & Nacht-Ruhe) | `queued` |
| Sicherheit | Sicherheit: Warnung bei Geräteaktivität im Abwesend-Modus | `single` |
| Smart Covers | Smart Covers: Himmelsrichtungen (Ost/Süd), Sonnenstrahlung & Blendschutz | `queued` |
| Smart Covers | Smart Covers: Sonnenuntergang & Abendschluss (Licht-Übergabe) | `queued` |
| Smart Covers & Lighting | Smart Covers & Lighting: Wochenende & Sonne (TV / Gaming-PC -> Licht aus & Rolladen hoch) | `parallel` |
| Smart Desk | Smart Desk: OmniDesk Peripherie-Status bei PC-Offline zurücksetzen | `restart` |
| Smart Desk | Smart Desk: Schreibtisch-Strom Fail-Safe & Gaming-PC Steuerung | `parallel` |
| Smart Home | Smart Home: Leiser Modus nach 12 Stunden automatisch beenden | `single` |
| Smart Lighting | Smart Lighting: Bett-Glühbirne nach Stromausfall ausschalten | `single` |
| Smart Lighting | Smart Lighting: Manuelle Übersteuerung erkennen (60 Min. + Per-Lamp OFF-Lock) | `parallel` |
| Smart Lighting | Smart Lighting: Schlafzimmer (PC, TV, Rollläden, Adaptive Lighting & Lux) | `restart` |
| Smart Lighting | Smart Lighting: TV Screensaver Wallpaper Sync (Govee H6199 Hybrid) | `single` |
| Smart Lighting | Smart Lighting: TV/Media State Machine (Wohnzimmer & Schlafzimmer, Apps, Pause, Credits & AL) | `restart` |
| Smart Lighting | Smart Lighting: Wohnzimmer (TV, Switch, Rollläden, Adaptive Lighting & Lux) | `restart` |
| Smart Lighting | Smart Lighting: Wohnzimmer Lampen-Wiederverbindung bei TV-Betrieb | `parallel` |
| Smart Lighting | Smart Lighting: Wohnzimmer Session-Reset & Ambilight Watchdog | `single` |
| Smart Night | Smart Night: Vergessene Lichter & TV abschalten (Hybrid + 20m Opt-Out) | `restart` |
| Smart Presence | Smart Presence: Gast-Modus automatisch verwalten | `restart` |
| Smart Presence | Smart Presence: Gehen, 30-Min PC Auto-Sleep, Pre-Arrival & Heimkommen | `queued` |
| Smart Sleep & Wake | Smart Sleep & Wake: Schlafmodus, Wecker-Lichtrampe, Rollläden & Briefing | `queued` |
| Smart Vacuum | Smart Vacuum: James Reinigung, Türen, Fehler, Wartung & Wasser-Reset | `queued` |
| Soziales | Soziales: Gruppentreffen Reminder (3 Tage vorher) | `single` |
| Soziales | Soziales: 🎲 Brettspieltreff Umfragen | `single` |
| Sport | Sport: Boulderwelt Durchschnitte aktualisieren (Tag & 17–19 Uhr) | `single` |
| Sport | Sport: 🏸 Squash Wochenplanung | `single` |
| Sport | Sport: 🧗 Bouldering Wochenplanung | `single` |
| Sport | Sport: 🧗 Boulderwelt gerade ungewöhnlich leer (Pausiert) | `single` |
| Staubsauger | Staubsauger: James Raumreinigung (Zonen 1–6) | `single` |
| Sync | Sync: Wohnzimmer TV, Lautsprecher & Schlafzimmer-Weglicht | `queued` |
| System | System: Benachrichtigung nach Home Assistant Neustart | `single` |
| System | System: Home Assistant RAM-Auslastung Warnung (>86% / >92%) | `queued` |
| System | System: Nicht erreichbare Geräte melden (Kritisch vs. Digest) | `single` |
| System | System: Sonntag Nacht HA Core & OS Updates (mit Backup) | `single` |
| System | System: Zeitumstellung Erinnerung (Morgen & Heute) | `single` |
| Telefon | Telefon: Eingehender Anruf (Unified Alert, Medienpause & Raum-Ansage) | `restart` |
| Telegram | Telegram: Dringende Durchsage (/urgent) | `single` |
| Telegram | Telegram: Einheitlicher HA Command- & Dashboard-Hub (/ha, /status, /food, /weather, /admin) | `queued` |
| Telegram | Telegram: Morphe AutoBuilds Deploy | `queued` |
| Telegram | Telegram: Virtuelle Klingel (/klingel) | `single` |
| Urlaub | Urlaub: Anwesenheitssimulation (Abendlicht) | `single` |
| Urlaub & Sicherheit | Urlaub & Sicherheit: Fernabwesenheit absichern & bei Ankunft entsichern | `queued` |
| VoIP | VoIP: Jarvis OmniRoute Anruf- & Hangup-Bridge | `parallel` |
| Volleyball | Volleyball: Beachvolleyball-Umfrage bei warmen Sonntagen | `single` |
| Volleyball | Volleyball: Erinnerung via Kadermanager (2. Mannschaft / Tischabwischer) | `single` |
| Volleyball | Volleyball: Erinnerung via Kadermanager (Zorro & Doppelspieltag) | `single` |
| Volleyball | Volleyball: Neuer Kadermanager Kommentar (2. Mannschaft / Tischabwischer) | `single` |
| Volleyball | Volleyball: Neuer Kadermanager Kommentar (Zorro / 3. Mannschaft) | `single` |
| Volleyball | Volleyball: Spieler-Alarm Mannschaft 2 (<7 Zusagen) | `single` |
| Volleyball | Volleyball: Teilnehmer-Übersicht für Trainer (3h vorher) | `single` |
| Volleyball Training | Volleyball Training: Neue E-Mail-Anfrage an WhatsApp weiterleiten | `queued` |
| Wetter | Wetter: DWD Unwetterwarnungen (5 Freunde · OmniRoute HTML) | `queued` |
| WhatsApp Bot | WhatsApp Bot: Einheitlicher Befehls- & Reaktions-Router | `parallel` |
| Wohnung | Wohnung: Fenster-Offen Regen- & Kältewächter (Tado) | `single` |
| Wohnung | Wohnung: Physische Türklingel (Matter Sensor) | `single` |
| Wohnzimmer | Wohnzimmer: Nintendo Switch Dock Auto-Sparer (Nacht/Abwesend) | `single` |
| Wohnzimmer TV | Wohnzimmer TV: Multiroom Musik Auto Audio-Only (Countdown) | `restart` |
| Wohnzimmer TV | Wohnzimmer TV: Smarter Musik Audio-Only Vorschlag | `queued` |
| Wohnzimmer TV | Wohnzimmer TV: Standby-Sparer (USB & LEDs nach 45 Min. aus) | `single` |
| Wohnzimmer TV | Wohnzimmer TV: Strom aus wenn Gaming PC danach startet | `restart` |
| Wurstserver | Wurstserver: Erinnerung vor Deadline | `single` |
<!-- ha-docs:auto-end -->

[← Back to Docs Hub](index.md)
