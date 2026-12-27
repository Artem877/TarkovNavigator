<div align="center">
<img src="assets/navigator.png" width="120" alt="Tarkov Navigator logo">

# TARKOV NAVIGATOR

**Maps. Quests. Raid preparation.**

[Download for Windows](https://github.com/Artem877/TarkovNavigator/releases) · [Русский](README.md) · [Rights holders](RIGHTS.md)

![Code MIT](https://img.shields.io/badge/Code-MIT-green) ![Maps CC BY-NC-SA](https://img.shields.io/badge/Maps-CC%20BY--NC--SA%204.0-E5B775)
[Project website](https://artem877.github.io/TarkovNavigator/?lang=en) · [Press kit](docs/press/README.md)

![Windows EXE v0.3.6 downloads](https://img.shields.io/github/downloads/Artem877/TarkovNavigator/v0.3.6/TarkovNavigator-Setup-v0.3.6.exe?label=Windows%20EXE%20v0.3.6)

</div>

A standalone desktop companion for Escape from Tarkov on Windows 11. Version 0.3.6 beta; Russian and English UI.

## Features

- Temporary UNTAR Control tab with a date-based countdown, quest list, raid rules and document types by map; local personal map pins and quest screenshot galleries. The Guiding Hand is available in all modes. Details: [SEASON_2.md](SEASON_2.md).
- Optional first-run tutorial with eight illustrated steps, skip and replay via Settings → Tutorial.
- Searchable snapshot of 539 distinct quests across PvP (512), PvE (508) and seasonal PvP (475), with separate progress, conditions and map pins. Select the mode in General settings and restart.
- Community maps, spawn areas, extracts, manual objective selection and approximate visit-order planning.
- Quest dependencies, separate pinnable quest cards and raid preparation checklists.
- Local Windows OCR or text import with review of matches and preceding quest parts.
- Local progress, backup, optional tray/startup, opacity, scale and keyboard shortcuts.

## Install
Download the Windows x64 installer from [Releases](https://github.com/Artem877/TarkovNavigator/releases). For developers, the source ZIP can also be started using Python 3.12 x64 and START.bat.

The program is an unofficial fan-made tool. It does not read the game's memory, control the game, track position in real time, or poll the game in the background. The quest dataset is a PvP, PvE and seasonal snapshots dated 2026-12-26 plus curated community supplement from 2026-12-27, not live data. Some data and guides are still in Russian. Routes are approximations, not safe navigation instructions.

Maps are supplied under CC BY-NC-SA 4.0 and upstream authors' anti-cheat restrictions. See [LICENSES.md](LICENSES.md) and [MAPS.md](MAPS.md). Data sources include Tarkov.dev. Game names and trademarks belong to their owners. No affiliation with Battlestate Games.

[Russian README](README.md) · [Changelog](CHANGELOG.md) · [Issues](https://github.com/Artem877/TarkovNavigator/issues)

## Windows x64 installer
Download `TarkovNavigator-Setup-v0.3.6.exe` from [Releases](https://github.com/Artem877/TarkovNavigator/releases), run the installer and launch from Start. No separate Python installation or admin rights required. The installer is unsigned; verify its SHA-256 in the release. Source ZIP remains available. Update notices check GitHub at startup and every six hours when enabled; the user decides whether to download and install. Installed builds can download a verified full or compatible delta ZIP, apply it and restart inside the app; failed update self-tests trigger rollback. No persistent updater service. Close the app (including its tray icon) before installing updates. Progress lives separately in AppData.

![Quest catalog](docs/screenshots/quests.png)
![Map planner](docs/screenshots/maps.png)

[View the tutorial preview](docs/tutorial-preview.png).

## Licensing and contact
[MIT code license](LICENSE) · [Third-party notices](LICENSES.md) · [License review](docs/LICENSE_AUDIT.md) · [Legal notice](LEGAL.md) · [Rights holders](RIGHTS.md) · [Contributing](CONTRIBUTING.md)
