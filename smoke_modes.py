import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from app import QApplication,Window,QuestStore,Preferences
from catalog_data import catalogue,progress_name
from settings_ui import SettingsDialog
from theme import STYLE,palette
import map_ui
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setPalette(palette())
with tempfile.TemporaryDirectory() as d:
    p=Path(d);map_ui.PROFILE=p/'raid_progress.json'
    for mode,count in [('regular',512),('pve',508),('pvp-season',475)]:
        prefs=Preferences(p/'settings.json');prefs.save({'game_mode':mode})
        store=QuestStore(p/progress_name('quest_status',mode),mode)
        w=Window(store,prefs);w.show();app.processEvents()
        assert w.quest_page.proxy.rowCount()==count
        w.quest_page.location.setCurrentIndex(w.quest_page.location.findData('any'))
        assert w.quest_page.proxy.rowCount()==sum(q['any_location'] for q in store.by_id.values())
        w.quest_page.reset_filters()
        q=next(q for q in store.by_id.values() if q['any_location'] and q['any_raid_objective'])
        w.quest_page.select_quest(q['id']);assert 'Любая локация' in w.quest_page.info.text()
        w.open_maps();assert w.raid_window.mode==mode
        w.open_tree(q['id']);w.tree_window.open_popup(q['id']);assert q['id'] in w.tree_window.cards
        dlg=SettingsDialog(w);assert dlg.game_mode.currentData()==mode;dlg.close()
        w.tree_window.close();w.raid_window.close();w.close();app.processEvents()
print('PvP, PvE, seasonal mode, any-location filter, map/tree cards, settings OK')
