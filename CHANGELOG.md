## Unreleased — patch 1.4.0.0 support
- Temporary UNTAR Control overview, date countdown, rules and document types by map.
- Curated offline quest supplement: The Guiding Hand (all modes) and early UNTAR tasks (seasonal only); pending steps explicitly marked.
- Approximate quest areas and private document pins; End of the Line listed without invented geometry.
- Local user screenshot gallery and sourced landmark references across quest cards.


# v0.3.6 beta

- Three separate offline quest modes: 506 PvP, 502 PvE, 465 seasonal PvP; 529 distinct quest IDs in total.
- Explicit combat objectives: target type, hit vs elimination, count, weapon variants, gear, distance, body part, time and effects.
- Any-location filter, distinct Arena and missing-coordinate states; clearer factual objectives and named points.
- Existing PvP progress retained, additional modes have independent quest and raid files. Rebuild utility for future API snapshots.

# v0.3.5 beta

- Early asynchronous update check on startup and two delayed retries on transient failures.
- Pending notifications appear when returning to any Navigator window, including maps and quest tree; no notifications over the game or modal dialogs.
- Manual checks can still show skipped versions; automatic opt-out is respected.

# v0.3.4 beta

- Optional eight-step first-run tutorial in Russian and English, with real example screenshots.
- Skip, back/next, enlarge illustrations, and replay from the Settings menu or General settings.
- Local tutorial preference only; existing quest and raid progress stay unchanged.

# v0.3.3 beta

- In-app Windows update download and installation; no browser required after installing 0.3.3.
- Versioned SHA-256 manifest, full and optional delta ZIPs, transactional replacement and rollback on failed startup self-test.
- No continuous updater process.

# v0.3.2 beta

- MIT for original code only, bilingual legal notice and rights-holder contact.
- License review and source archive / native binary inventory workflow.
- Trim unnecessary Qt plugins (including Qt Virtual Keyboard) from the Windows installer and replace previous runtime on upgrade.
- Updated README, issue templates, and about screen.

# v0.3.1 beta

- Windows x64 standalone per-user installer and no-console executable.
- Optional automatic release notifications, beta filter and skip version.
- Updated source documentation and UI screenshots.
- Frozen app and installer smoke tests in CI.

# Changelog

## 0.3.0 — first public beta
- Public Windows source package and bilingual documentation.
- No user's personal data in the source or new-install defaults.
- GitHub update check includes published beta versions; downloads are manual.
- Manual route-goal selection, quest progress import and previous-part inference retained.
- Source/asset credits and third-party notices.

## 0.2.9
- No automatically selected objectives when opening or switching maps; spawn changes do not add objectives.
- Preparation depends only on manually selected objectives.

## 0.2.8
- Transitive quest chain inference, explicit review of uncertain relationships and conflict protection.

## 0.2.7
- Local OCR/text import, hotkeys, scale, opacity, pinning and manual update check.

## 0.2.6 and earlier
- Settings, localization, quest catalogue, maps, route planner, preparation and separate quest cards.
