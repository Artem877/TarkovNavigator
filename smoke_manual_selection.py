import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
import map_ui
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    p=Path(d);map_ui.PROFILE=p/'raid_progress.json'
    store=QuestStore(p/'quest_status.json');m=next(m for m in map_ui.DATA['maps'] if m['key']=='woods');keys=list(dict.fromkeys(q['task'] for q in m['quests'] if not q['optional'] and not q['alternative'] and q['task'] in store.by_id))[:4];store.set_statuses({k:'active' for k in keys});w=Window(store);w.open_maps();r=w.raid_window
    app.processEvents()
    assert len(store.active_ids())==len(keys) and not r.completed
    assert r.only_active.isChecked() and r.qlist.count()>0 and not r.checked
    assert all(r.qlist.item(i).checkState()==Qt.Unchecked for i in range(r.qlist.count()))
    assert r.prep_btn.text().endswith('(0)')
    # Spawn choice must not auto-select goals, including alternatives.
    r.spawn.setCurrentIndex(1);assert not r.checked
    r.only_active.setChecked(False);r.only_active.setChecked(True);assert not r.checked
    key=r.qlist.item(0).data(Qt.UserRole);r.qlist.item(0).setCheckState(Qt.Checked)
    assert r.checked=={key} and len(r.selected_goals())==1
    r.exit.setCurrentIndex(1);r.confirm.setChecked(True);r.calculate();assert len(r.route)==3
    r.clear_checked();r.spawn.setCurrentIndex(min(2,r.spawn.count()-1));assert not r.checked
    new_goal=next(q for q in r.m['quests'] if q['task'] in store.by_id and store.status(q['task'])=='new')
    store.set_status(new_goal['task'],'active');assert not r.checked
    other=list(dict.fromkeys(q['task'] for q in r.m['quests'] if q['task'] in store.by_id and store.status(q['task'])=='new'))[:2]
    if len(other)==2:store.set_statuses({k:'active' for k in other});assert not r.checked
    # Bulk action remains optional and explicitly selects required goals.
    r.select_active_goals();assert r.checked
    r.clear_checked();idx=(r.map_combo.currentIndex()+1)%r.map_combo.count()
    r.map_combo.setCurrentIndex(idx);assert not r.checked
    w.close()
print('Manual goal selection with synthetic progress OK')
