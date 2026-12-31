<div align="center">
<img src="assets/navigator.png" width="120" alt="Tarkov Navigator logo">

# TARKOV NAVIGATOR

**Maps. Quests. Raid preparation.**

[Download for Windows](https://github.com/Artem877/TarkovNavigator/releases) · [Русский](README.md) · [Rights holders](RIGHTS.md)

![Code MIT](https://img.shields.io/badge/Code-MIT-green) ![Maps CC BY-NC-SA](https://img.shields.io/badge/Maps-CC%20BY--NC--SA%204.0-E5B775)
[Project website](https://artem877.github.io/TarkovNavigator/?lang=en) · [Press kit](docs/press/README.md)

![Windows EXE v0.3.12 downloads](https://img.shields.io/github/downloads/Artem877/TarkovNavigator/v0.3.12/TarkovNavigator-Setup-v0.3.12.exe?label=Windows%20EXE%20v0.3.12)

</div>

A standalone desktop companion for Escape from Tarkov on Windows 11. Version 0.3.12 beta; Russian and English UI.

**v0.3.12:** 202 distinct quests with verified source galleries (1,028 image references at audit time), 23 more candidates checked on demand, and 27 detailed walkthroughs (26 for PvE). Independent UNTAR Control profile retained.

## Features
- **Landmark screenshots:** on-demand online galleries for 202 confirmed quests across three modes, 23 additional candidates checked when opened (internet required), illustrated source links and local own/authorized screenshots. Third-party gameplay screenshots are not bundled. [Quest guide audit](QUEST_AUDIT_2026-12-31.md).
- The **UNTAR Control** tab is a separate character with an empty starting profile. It uses the seasonal PvP catalogue (465 quests, snapshot 2026-12-26) but never copies prior seasonal or main progress. Import or mark quests again; chains can differ and some current UNTAR quests may be absent. Raid completion, optional stash snapshot and profile data are isolated.
- Optional first-run tutorial with eight illustrated steps, skip and replay via Settings → Tutorial.
- Searchable snapshot of 529 distinct quests across PvP (506), PvE (502) and seasonal PvP (465), with separate progress, conditions and map pins. Select the mode in General settings and restart.
- Community maps, spawn areas, extracts, manual objective selection and approximate visit-order planning.
- Quest dependencies, separate pinnable quest cards and raid preparation checklists.
- Local Windows OCR or text import with review of matches and preceding quest parts.
- Local progress, backup, optional tray/startup, opacity, scale and keyboard shortcuts.

## Install
Download the Windows x64 installer from [Releases](https://github.com/Artem877/TarkovNavigator/releases). For developers, the source ZIP can also be started using Python 3.12 x64 and START.bat.

The program is an unofficial fan-made tool. It does not read the game's memory, control the game, track position in real time, or poll the game in the background. The quest dataset is a PvP, PvE and seasonal snapshots dated 2026-12-26, not live data. Some data and guides are still in Russian. Routes are approximations, not safe navigation instructions.

Maps are supplied under CC BY-NC-SA 4.0 and upstream authors' anti-cheat restrictions. See [LICENSES.md](LICENSES.md) and [MAPS.md](MAPS.md). Data sources include Tarkov.dev. Game names and trademarks belong to their owners. No affiliation with Battlestate Games.

[Russian README](README.md) · [Changelog](CHANGELOG.md) · [Issues](https://github.com/Artem877/TarkovNavigator/issues)

## Windows x64 installer
Download `TarkovNavigator-Setup-v0.3.12.exe` from [Releases](https://github.com/Artem877/TarkovNavigator/releases), run the installer and launch from Start. No separate Python installation or admin rights required. The installer is unsigned; verify its SHA-256 in the release. Source ZIP remains available. Update notices check GitHub at startup and every six hours when enabled; the user decides whether to download and install. Installed builds can download a verified full or compatible delta ZIP, apply it and restart inside the app; failed update self-tests trigger rollback. No persistent updater service. Close the app (including its tray icon) before installing updates. Progress lives separately in AppData.

![Quest catalog](docs/screenshots/quests.png)
![Map planner](docs/screenshots/maps.png)

[View the tutorial preview](docs/tutorial-preview.png).

## Licensing and contact
[MIT code license](LICENSE) · [Third-party notices](LICENSES.md) · [License review](docs/LICENSE_AUDIT.md) · [Legal notice](LEGAL.md) · [Rights holders](RIGHTS.md) · [Contributing](CONTRIBUTING.md)
