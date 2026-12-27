"""Exercise the two profiles with shared quest IDs and separate local state."""
import os,tempfile,json,zipfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from unittest.mock import patch
from app import QApplication,Window,QuestStore,Preferences,QDialog
from catalog_data import progress_name
from settings_model import make_backup
from quest_import_ui import ImportDialog
from theme import STYLE,palette
from i18n import set_language
import map_ui,untar_profile as untar
from PySide6.QtCore import QCoreApplication,QEvent
from shiboken6 import isValid

app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setPalette(palette())
with tempfile.TemporaryDirectory() as d:
    p=Path(d);map_ui.PROFILE=p/'raid_progress.json'
    # Even if existing 'seasonal PvP' is selected, UNTAR starts from zero.
    prefs=Preferences(p/'settings.json');prefs.save({'game_mode':'pvp-season'})
    main=QuestStore(p/progress_name('quest_status','pvp-season'),'pvp-season')
    main_key=next(iter(main.by_id));other=next(k for k in main.by_id if k!=main_key)
    import_key=next(k for k,q in main.by_id.items() if k not in (main_key,other) and q['en'] and sum(x['en']==q['en'] for x in main.by_id.values())==1)
    main.set_status(main_key,'done');main.set_status(other,'active')
    main_original=main.path.read_bytes()
    main_raid=p/progress_name('raid_progress','pvp-season');main_raid.write_text(json.dumps({'completed':['main-marker']}))
    w=Window(main,prefs);w.show();app.processEvents()
    assert w.profile_tabs.count()==2 and w.quest_store is main
    assert w.untar_store.path==untar.quest_path(p) and not untar.quest_path(p).exists()
    assert w.untar_store.status(main_key)=='new' and not w.untar_store.active_ids()
    assert w.untar_store.data['snapshot']==main.data['snapshot']
    # Main-snapshot visibility is also scoped to its own profile.
    stash=p/'stash.json';stash.write_text(json.dumps({'version':1,'grids':{'root':{}},'items':{'key':{'id':'key','name':'Key','parent':'root','category':'Other'}}}))
    assert w.load_snapshot(stash)
    w.open_maps();assert w.raid_window.completed=={'main-marker'}
    w.open_tree(main_key);main_card=w.tree_window.open_popup(main_key)
    w.profile_tabs.setCurrentIndex(1);app.processEvents()
    assert w.quest_store is w.untar_store and w.quest_page is w.untar_page
    assert w.snapshot is None and not w.reload_action.isEnabled()
    assert w.raid_window is None and w.tree_window is None and (not isValid(main_card) or not main_card.isVisible())
    assert w.quest_page.proxy.rowCount()==465 and not w.untar_store.active_ids()
    assert w.quest_page.current()['level']==1 and w.quest_page.proxy.index(0,2).data()==1
    w.quest_page.select_quest(main_key);w.quest_page.state_buttons['active'].click()
    assert main.status(main_key)=='done' and w.untar_store.status(main_key)=='active'
    def fake_import(dialog):
        assert dialog.store is w.untar_store and not dialog.infer.isChecked()
        assert untar.NAME in dialog.windowTitle()
        dialog.text.setPlainText(dialog.store.by_id[import_key]['en']);dialog.preview();dialog.commit()
        assert dialog.added==1
        return QDialog.Accepted
    with patch.object(ImportDialog,'exec',fake_import):w.open_import()
    assert w.untar_store.status(import_key)=='active' and main.status(import_key)=='new'
    assert main.path.read_bytes()==main_original
    w.open_maps();assert w.raid_window.profile==untar.raid_path(p) and not w.raid_window.completed
    w.raid_window.completed.add('untar-marker');w.raid_window.save_progress()
    assert json.loads(main_raid.read_text())['completed']==['main-marker']
    w.open_tree(main_key);card=w.tree_window.open_popup(main_key)
    assert card.store is w.untar_store and untar.NAME in card.windowTitle()
    w.profile_tabs.setCurrentIndex(0);app.processEvents()
    assert w.quest_store is main and w.snapshot_path==str(stash) and w.reload_action.isEnabled()
    assert w.raid_window is None and w.tree_window is None and (not isValid(card) or not card.isVisible())
    assert main.status(main_key)=='done' and main.status(other)=='active'
    z=p/'backup.zip';assert make_backup(z,p)==4
    with zipfile.ZipFile(z) as f:assert {untar.QUEST_FILE,untar.RAID_FILE,main.path.name,main_raid.name}==set(f.namelist())
    w.close();QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete)
    w=Window(QuestStore(main.path,'pvp-season'),prefs);w.show();w.profile_tabs.setCurrentIndex(1);app.processEvents()
    assert w.untar_store.status(main_key)=='active' and w.untar_store.status(import_key)=='active'
    w.open_maps();assert w.raid_window.completed=={'untar-marker'}
    w.close();QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete)
    set_language('en')
    w=Window(QuestStore(p/'main-en.json'),Preferences(p/'en-settings.json'));w.show();w.profile_tabs.setCurrentIndex(1);app.processEvents()
    assert w.profile_tabs.tabText(0)=='Main character' and w.profile_tabs.tabText(1)==untar.NAME
    assert 'SEPARATE CHARACTER' in w.findChild(type(w.quest_page.name),'untarTitle').text()
    w.close();set_language('ru')
print('UNTAR: independent progress, import, route files, tree/cards, stash, backup, reopening and RU/EN OK')
