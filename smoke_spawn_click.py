import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from PySide6.QtTest import QTest
import map_ui
from quest_model import QuestStore
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    map_ui.PROFILE=Path(d)/'raid.json';r=map_ui.RaidWindow(quest_store=QuestStore(Path(d)/'quests.json'));r.show();app.processEvents()
    r.map_combo.setCurrentIndex(next(i for i,m in enumerate(map_ui.DATA['maps']) if m['key']=='shoreline'));app.processEvents();r.view.fit_map()
    assert r.spawn.count()==29
    # Click a visible marker in screen coordinates, not by calling the handler.
    s=next(i for i in r.view.scene_obj.items() if i.data(0)=='spawn' and isinstance(i,QGraphicsEllipseItem))
    point=r.view.mapFromScene(s.rect().center());expected=s.data(1)
    QTest.mouseClick(r.view.viewport(),Qt.LeftButton,Qt.NoModifier,point);app.processEvents()
    assert r.spawn.currentData()==expected,(expected,r.spawn.currentData())
    r.exact_spawns.setChecked(True);app.processEvents();assert r.spawn.count()==131 and r.spawn.currentData()==expected
    r.exact_spawns.setChecked(False);assert r.spawn.count()==29 and r.spawn.currentData()==expected
    r.close()
print('Spawn click smoke test OK')
