import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from quest_model import QuestStore
import map_ui
a=QApplication([]);a.setStyle('Fusion');a.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'quest.json';map_ui.PROFILE=Path(d)/'raid.json'
    w=Window(QuestStore(p));w.show();a.processEvents();q=w.quest_page;assert q.proxy.rowCount()==506
    q.location.setCurrentIndex(q.location.findData('none'));assert q.proxy.rowCount()==271;q.reset_filters()
    q.search.setText('ice cream cones');assert q.proxy.rowCount()==1
    q.search.setText('Рожки для мороженого');assert q.proxy.rowCount()==1
    q.table.selectRow(0);key=q.current()['id'];q.state_buttons['active'].click();assert w.quest_store.status(key)=='active'
    assert QuestStore(p).status(key)=='active';q.map_btn.click();a.processEvents()
    r=w.raid_window;assert r.only_active.isChecked() and r.qlist.count()==1 and r.show_quests.isChecked()
    # Optional objective stays unselected until manually checked.
    assert not r.checked
    r.qlist.item(0).setCheckState(Qt.Checked);assert len(r.checked)==1
    # A newly active goal is visible but does not enter the plan automatically.
    mandatory=next(t for t in r.m['quests'] if not t['optional'] and not t['alternative'] and t['task']!=key)
    w.quest_store.set_status(mandatory['task'],'active');assert mandatory['id'] not in r.checked
    r.search.clear();r.marker_clicked('quest',mandatory['id']);assert mandatory['id'] in r.checked
    r.search.clear();r.spawn.setCurrentIndex(1);r.exit.setCurrentIndex(1);r.confirm.setChecked(True);r.calculate();assert len(r.route)>=3
    w.quest_store.set_status(mandatory['task'],'done');assert mandatory['id'] not in r.checked
    r.close();q.reset_filters();q.status.setCurrentIndex(q.status.findData('active'));assert q.proxy.rowCount()==1
    q.table.selectRow(0);q.state_buttons['done'].click();assert q.proxy.rowCount()==0 and w.quest_store.status(key)=='done'
    w.close()
print('Quest UI smoke test OK')
