# v0.3.12 beta — expanded landmark galleries

- 202 distinct quest IDs matched to credited picture guides containing 1,028 source-image references at audit time; 23 further matched index entries are checked on demand without claiming confirmed pictures.
- Fetch the selected guide only on demand; verify the exact quest ID, game-mode signature, gallery and attribution, then render up to 12 thumbnail images inline. Existing curated captions and local attachments remain intact.
- Rate-limit backoff, timeout/offline fallback, no background catalogue crawl and no external files bundled. Quest catalogues/conditions, profiles, progress, maps, and the 27 written walkthroughs are unchanged.

# v0.3.11 beta — inline landmark previews

- Show 18 attributed, directly linked screenshots in six early quest guides, including Operation Aquarius room 206, in the catalog and separate quest cards. Local attachments remain unchanged.
- Load selected quest images asynchronously, with bounded memory, timeout and offline fallback; images can be hidden and opened at full size in the source browser. No game image files are redistributed.
- Quest conditions, catalogues, progress, profiles and maps remain unchanged.

# v0.3.10 beta — quest guides and landmarks

- Restore the landmark gallery in quest cards and pop-out cards, with local screenshot attachments, captions and previews; links to illustrated sources.
- 17 new detailed walkthroughs, 10 existing ones updated: 27 in PvP and seasonal PvP, 26 in PvE, shown only when their audited structured conditions match.
- Audit all 529 distinct quest IDs, preserve offline catalogues, dependencies, progress and independent UNTAR character. New season tasks await an authoritative API refresh; third-party screenshots are not bundled.

# v0.3.9 beta — UNTAR character tab

- Separate blue-themed UNTAR Control character with its own local quest and raid files, independent import, cards, and optional stash snapshot. No automatic transfer of main or pre-existing seasonal progress.
- Existing seasonal PvP data as a clearly labelled snapshot; known early quest levels first, with quest instructions before map previews.
- Backup includes both new progress files; main modes and existing saved files are unchanged.

# v0.3.8 beta — rollback

- Restore the v0.3.6 application, UI, and 529-quest catalogues. Withdraw the experimental UNTAR Control addition from v0.3.7.
- Publish under a higher version number so installed v0.3.7 copies can update normally; local user progress is not reset.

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
