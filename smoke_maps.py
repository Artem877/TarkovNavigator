import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
import map_ui
from PySide6.QtTest import QTest
a=QApplication([]);a.setStyle('Fusion');a.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as tmp:
    map_ui.PROFILE=Path(tmp)/'progress.json'
    w=Window(QuestStore(Path(tmp)/'quests.json'));w.show()
    w.open_maps();a.processEvents();r=w.raid_window
    assert r.m['key']=='woods' and r.ground_pixmap() is not None
    r.spawn.setCurrentIndex(1);r.exit.setCurrentIndex(1);r.confirm.setChecked(True)
    r.qlist.item(0).setCheckState(Qt.Checked);r.qlist.item(5).setCheckState(Qt.Checked)
    assert len(r.checked)==2
    r.calculate();assert r.order.count()==4 and len(r.route)==4
    r.experimental.setChecked(True);r.calculate();assert 'Грубый обход' in r.summary.text()
    r.order.setCurrentRow(1);r.mark_from_plan();assert len(r.completed)==1 and len(r.checked)==1;assert map_ui.PROFILE.exists()
    r.side.setCurrentIndex(1);assert r.spawn.currentData() is None and not r.route
    r.side.setCurrentIndex(0)
    for i in range(r.map_combo.count()):
        r.map_combo.setCurrentIndex(i);a.processEvents()
        if r.m['svg']:assert r.ground_pixmap() is not None
        if r.spawn.count()>1 and r.exit.count()>1:
            r.spawn.setCurrentIndex(1);r.exit.setCurrentIndex(1);r.confirm.setChecked(True);r.calculate();assert len(r.route)==2
    r.close();w.close()
print('Maps UI smoke test OK')
