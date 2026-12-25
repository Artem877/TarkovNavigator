import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from quest_import_ui import ImportDialog
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    p=Path(d);s=QuestStore(p/'quest_status.json');w=Window(s);w.show();app.processEvents()
    keys={i:next(q['id'] for q in s.by_id.values() if q['ru']==f'Каратель. Часть {i}') for i in range(1,7)}
    s.set_status(keys[4],'active');s.set_status(keys[2],'active')
    dlg=ImportDialog(w,s);dlg.text.setPlainText('Каратель. Часть 4');dlg.preview()
    assert dlg.complete_table.rowCount()==3 and dlg.complete_selected()=={keys[i] for i in (1,2,3)}
    assert dlg.apply.isEnabled() # already active root backfills predecessors
    dlg.infer.setChecked(False);assert not dlg.apply.isEnabled();dlg.infer.setChecked(True);assert dlg.apply.isEnabled()
    dlg.clear_all.click();assert not dlg.apply.isEnabled();dlg.select_all.click();assert dlg.apply.isEnabled()
    dlg.commit();assert dlg.added==0 and dlg.completed==3
    assert s.status(keys[4])=='active' and s.status(keys[5])=='new' and all(s.status(keys[i])=='done' for i in (1,2,3))
    dlg2=ImportDialog(w,s);dlg2.text.setPlainText('Каратель. Часть 5\nКаратель. Часть 6');dlg2.preview()
    assert keys[5] not in dlg2.complete_selected()
    dlg2.reject();w.close()
print('Chain inference, confirmation, backfill, and conflict protection OK')
