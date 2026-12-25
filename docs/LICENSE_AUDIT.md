# Проверка лицензий / License review

Дата проверки / review date: 2026-12-25. This is a technical/documentary review, not a legal opinion or certification.

| Материал / Component | Источник и условия / Source and terms | Статус / Status |
|---|---|---|
| Original Python, PS1, BAT, VBS, build/test scripts | [MIT](../LICENSE) applies only to original program code | Documented / собственный код |
| `assets/{navigator.ico,navigator.png,check.png,chevron.png}` | Generated for Navigator by `make_brand.py`; no BSG logo or game image; not covered by the code grant as standalone artwork | Source reviewed |
| `maps/*.svg` (10 files) | [Shebuka / Tarkov.dev SVG maps](https://github.com/the-hideout/tarkov-dev-svg-maps), [CC BY-NC-SA 4.0](../maps/LICENSE.md), upstream anti-cheat terms; original files from assets.tarkov.dev; no edits to SVG source | Attribution and license present; no commercial use |
| `docs/screenshots/*.png` | Live UI screenshots from smoke tests, synthetic/empty profile; embedded map artwork remains CC BY-NC-SA with upstream attribution | Documented; retain credits |
| Coordinate metadata in `map_index.json` | [Tarkov.dev metadata](https://github.com/the-hideout/tarkov-dev/blob/main/src/data/maps.json), MIT notice [here](../maps/LICENSE-metadata.txt); API content separately below | Notice present |
| `quest_index.json`, `map_index.json`, `guide_index.json` | Reduced structured facts from [Tarkov.dev API](https://tarkov.dev/api), with multiple primary sources. No blanket license verified for underlying database/individual text and game IP | **Open:** confirm data redistribution rights; reduce/remove challenged material |
| `verified_guides.json` | Original factual summaries with source URLs (including community guides). No full source articles intentionally copied | **Open:** source-by-source text/provenance review; links alone are not licenses |
| `translations_en.json` | UI translations and factual game terms; names may derive from game or community data | Third-party names/terms excluded from code grant |
| Game names and marks | Descriptive references; no individual Battlestate Games license or endorsement verified | **Open:** confirm trademark and publisher terms before large-scale promotion |
| Python 3.12 runtime | [PSF v2 and incorporated notices](https://docs.python.org/3.12/license.html); include Python installation license | Build records runtime version and notice |
| PySide6 / Shiboken6 | [Qt for Python licensing](https://doc.qt.io/qtforpython-6/), [attributions](https://doc.qt.io/qtforpython-6/licenses.html); LGPLv3/GPLv3; distributed separately in onedir | GPL/LGPL texts and source links; verify corresponding source and bundled components |
| Qt Core, Gui, Widgets, Network, Svg and related plugins | [Qt licensing](https://doc.qt.io/qt-6/licensing.html), [Qt third-party licenses / SBOM](https://doc.qt.io/qt-6/licenses-used-in-qt.html), [LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations). The v0.3.1 installer compilation log shows unused Qt Virtual Keyboard (GPLv3/commercial), Qt PDF, QML and Quick DLLs. v0.3.2 trims unused plugins and DLLs via a Qt allowlist, validates native Qt imports, and tests the resulting binary. | v0.3.2 builds matching Qt module/PySide source archives as optional release assets, includes their attribution texts and inventories actual files; remaining full legal review open |
| PyInstaller / hooks / packaging dependencies | [PyInstaller license and bootloader exception](https://pyinstaller.org/en/stable/license.html). The exception permits distribution of the bundle subject to its dependencies; individual package notices are collected from installed metadata | Build tool review; inventory records shipped files and package metadata |
| Inno Setup | [Inno Setup licensing](https://jrsoftware.org/isinfo.php), [license](https://jrsoftware.org/files/is/license.txt); noncommercial use | Installer builder, not a license grant for its payload |
| Windows OCR / Windows APIs | OS facilities, PowerShell script shipped, no Windows OCR binary or screenshot dataset bundled by the project | Windows required for OCR; OS terms apply |
| Runtime redistributables and native DLLs | Actual binaries can vary with Python/Qt/PyInstaller versions. See generated runtime manifest and source links; file origins where identifiable | **Open:** verify any unmatched native components and exact redistributable terms |

## Before commercial distribution / Перед монетизацией
Do not monetize the bundle while it contains BY-NC-SA maps. Obtain necessary rights for primary dataset content, trademarks and any commercially restricted material; review complete binary licensing and jurisdiction-specific rules. MIT alone is insufficient. No written authorization from Battlestate Games has been obtained.

## Review process / Порядок проверки релиза
- Keep full map licenses, credits, MIT code license and legal/rights notices in source and installed builds.
- Generate a versioned binary inventory with path, size, SHA-256 and installed Python package ownership where identifiable. Inventory is evidence, not an automatically validated legal license list.
- Record exact Python/Qt/PySide versions and corresponding upstream source URLs; preserve package license texts, Qt notices and the GNU GPL/LGPL license texts. Review availability and completeness of exact sources and third-party attributions; request corrections through [RIGHTS.md](../RIGHTS.md) if a source link or notice is missing.
- For a definitive compliance review, inspect actual frozen binary contents, all native dependencies, Qt's module SBOM and applicable redistributable terms, verify all primary data permissions, and obtain legal advice. The v0.3.1 installer was built and run by CI, but a full per-DLL legal audit was not performed. Future inventory is intended to make this review reproducible.

## Previous release / Предыдущая версия
The v0.3.1 installer included unused Qt Virtual Keyboard (GPLv3 or commercial, [official module documentation](https://doc.qt.io/qt-6/qtvirtualkeyboard-index.html)). It was not used by Navigator deliberately; nevertheless its inclusion requires specific license compliance. Prefer v0.3.2 after its clean build succeeds. The previous binary should not be redistributed while this issue is outstanding.

Pillow ([license](https://pillow.readthedocs.io/en/stable/about.html#license)) is used only to generate original branding in `make_brand.py`, not required by the app.
