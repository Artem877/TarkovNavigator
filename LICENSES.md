# Third-party notices and licensing

## Navigator source
Original Navigator program code (Python, PowerShell, batch/VBS, build recipes and tests) is provided under the [MIT License](LICENSE), to the extent the contributors have rights in that code. Third-party resources, maps, datasets, artwork derived from maps, guide material and marks are excluded. The code license does not authorize commercial use of CC BY-NC-SA map material. See [LEGAL.md](LEGAL.md) and [RIGHTS.md](RIGHTS.md).

## Community maps (maps/*.svg)
Source: [Shebuka / Tarkov.dev SVG Maps Project](https://github.com/the-hideout/tarkov-dev-svg-maps); files were retrieved from https://assets.tarkov.dev/maps/svg/ and are preserved unchanged. Floor groups are selected when displayed.

Licensed CC BY-NC-SA 4.0: [full license](maps/LICENSE.md), [official deed](https://creativecommons.org/licenses/by-nc-sa/4.0/). The upstream project prohibits use in software designed for cheating or unfair advantage (including in-game radar, ESP and automation). See upstream README for details. Non-commercial standalone manual planning only; no live game tracking.

## Metadata
Map coordinate binding and landmark metadata are from [the-hideout/tarkov-dev](https://github.com/the-hideout/tarkov-dev/blob/main/src/data/maps.json); MIT notice: [maps/LICENSE-metadata.txt](maps/LICENSE-metadata.txt).

Quest names, coordinates and structured facts are from [Tarkov.dev API](https://tarkov.dev/api/) / https://json.tarkov.dev/endpoints (regular/PvP, PvE and pvp-season task snapshots, 2026-12-26; shared map backgrounds unchanged). Tarkov.dev describes its API as freely available for development. The API aggregates information from several sources; the API implementation license is not automatically a license for every underlying third-party asset. Retain source credits. Written quest summaries cite their source links; objective fields are transformed into factual summaries rather than bundled narrative dialogue. No extracted game images or recordings are bundled. The original interface screenshots in `docs/screenshots/` (also bundled as tutorial examples) and promotional compositions in `docs/press/` demonstrate the app and include map artwork; those map-derived elements retain CC BY-NC-SA 4.0 and upstream credits. Promotional images containing map artwork are shared under CC BY-NC-SA 4.0, with map attribution and noncommercial restriction. Original icon/UI assets in `assets/` were created for Navigator, separate from the MIT program-code grant.

## Online landmark previews (v0.3.11–0.3.12)

Selected quest cards directly reference gameplay screenshots hosted by [Asistarkov](https://asistarkov.com/en/quest/operation-aquarius/), whose quest guides credit the Escape from Tarkov Wiki and identify the CC BY-NC-SA license. Each preview links to its source and carries the Wiki/Asistarkov attribution, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) and Battlestate Games notice. These are online references for noncommercial use, not a grant of rights to game assets; game artwork remains the property of its respective owners. No external screenshot files or source-page HTML are bundled or written to disk by Navigator; only a bounded in-memory preview cache is used. For the expanded catalogue, only the selected source page is fetched, the exact quest ID and credit are checked, and the explicitly linked thumbnail is loaded. Source captions are displayed as attributed labels. A rate-limit response pauses requests; no catalogue crawling or automated retry occurs in the app. If a rights holder requests removal, remove the corresponding links. User-provided attachments remain local and separate.

## Dependencies
PySide6 / Qt: LGPLv3/GPLv3/commercial licensing as specified by Qt. Installed from PyPI in source mode. The Windows installer distributes shared libraries and notices separately; see packaging/BINARY_LICENSES.md and the installed licenses directory. See https://doc.qt.io/qtforpython-6/ and https://www.qt.io/licensing/open-source-lgpl-obligations. Python is obtained separately from python.org. Windows OCR uses the operating system's OCR capability.

Escape from Tarkov and related game names belong to their respective owners. Tarkov Navigator is an independent, unofficial project.

## Review status
See [docs/LICENSE_AUDIT.md](docs/LICENSE_AUDIT.md) for the itemized review, known gaps and binary inventory process. No blanket certification of all upstream rights or game publisher approval is made.
