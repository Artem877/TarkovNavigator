"""Offscreen visual and navigation smoke check; no game interaction."""
import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from app import QApplication,Window,QuestStore
from theme import STYLE,palette,app_icon
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
app=QApplication([]);app.setStyle('Fusion');app.setPalette(palette());app.setStyleSheet(STYLE);app.setWindowIcon(app_icon())
assert not app.windowIcon().isNull()
assert {16,32,48,256}.issubset({s.width() for s in app.windowIcon().availableSizes()})
out=Path(os.environ.get('NAV_PREVIEWS',tempfile.mkdtemp()))
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    import map_ui;map_ui.PROFILE=Path(d)/'raid.json'
    w=Window(QuestStore(Path(d)/'quests.json'));w.resize(1440,900);w.show();app.processEvents()
    q=next(q for q in w.quest_store.by_id.values() if q['ru'].startswith('Анестезия'))
    w.quest_page.select_quest(q['id']);app.processEvents();w.grab().save(str(out/'quests.png'))
    w.open_quest_map(next(iter(q['geo'])),q['id']);r=w.raid_window;r.resize(1440,900);app.processEvents()
    r.only_active.setChecked(False)
    for i in range(r.qlist.count()):
        r.qlist.item(i).setCheckState(Qt.Checked)
    app.processEvents();r.grab().save(str(out/'maps.png'))
    r.open_preparation();app.processEvents();r.prep_dialog.grab().save(str(out/'preparation.png'));r.prep_dialog.close()
    w.open_tree('5a68663e86f774501078f78a');app.processEvents();w.tree_window.view.fit_graph();app.processEvents();w.tree_window.grab().save(str(out/'tree.png'));w.tree_window.close()
    r.resize(1050,620);app.processEvents();r.view.fit_map();app.processEvents();r.grab().save(str(out/'compact-map.png'))
    w.resize(900,600);app.processEvents();w.grab().save(str(out/'compact-quests.png'));w.close()
print('Design smoke OK:',out)
