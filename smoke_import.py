import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from quest_import_ui import ImportDialog
from i18n import set_language
from PySide6.QtGui import QKeySequence
app=QApplication([])
for language in ('ru','en'):
    set_language(language)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);prefs=Preferences(p/'settings.json');prefs.save({'language':language,'opacity':85,'scale':110,'pin_cards':True})
        store=QuestStore(p/'quest_status.json');w=Window(store,prefs);w.show();app.processEvents()
        # Pick exact titles that are unique in catalog.
        from quest_import import match_lines
        qs=[q for q in store.by_id.values() if match_lines(q['en'],store.by_id)[0][1]==q['id']][:3]
        store.set_status(qs[2]['id'],'done');dlg=ImportDialog(w,store);dlg.text.setPlainText('\n'.join(q['en'] for q in qs));dlg.preview()
        assert dlg.table.rowCount()==3 and dlg.apply.isEnabled();dlg.commit()
        assert dlg.added==2 and store.status(qs[2]['id'])=='done' and store.active_ids()=={q['id'] for q in qs[:2]}
        assert len(w.shortcuts)==5;w.open_tree(qs[0]['id']);card=w.tree_window.open_popup(qs[0]['id']);app.processEvents()
        assert card.windowFlags()&Qt.WindowStaysOnTopHint and card.opacity.value()==85
        card.pin.setChecked(False);assert not card.windowFlags()&Qt.WindowStaysOnTopHint
        card.close();w.close();app.processEvents()
print('Bulk import, shortcuts, pin and opacity controls OK')
