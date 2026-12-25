import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from pathlib import Path
import map_ui
from quest_tree_ui import QuestTreeDialog
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    map_ui.PROFILE=Path(d)/'raid.json';w=Window(QuestStore(Path(d)/'quests.json'));w.show();app.processEvents()
    key='5a68663e86f774501078f78a'
    w.open_tree(key);app.processEvents();tree=w.tree_window
    assert tree.focus_id==key and len(tree.node_items)>1
    other=next(k for k in tree.node_items if k!=key);tree.select_node(other);tree.open_selected();assert tree.isVisible() and tree.cards[other].isVisible();tree.cards[other].catalog_btn.click();assert w.quest_page.current_id==other;tree.cards[other].close()
    w.open_maps();r=w.raid_window;r.map_combo.setCurrentIndex(next(i for i,m in enumerate(map_ui.DATA['maps']) if m['key']=='shoreline'));app.processEvents()
    point=next(q for q in r.m['quests'] if q['task']==key)
    r.marker_clicked('quest',point['id']);r.open_preparation();app.processEvents();p=r.prep_dialog
    assert p.data['tasks']==[key] and any('306' in ' '.join(row['items']) for row in p.row_map.values())
    item=p.tree.topLevelItem(0).child(0);item.setCheckState(0,Qt.Checked);assert len(p.packed)==1
    r.search.setText('abcxyz');assert p.data['tasks']==[key] and len(p.packed)==1
    r.marker_clicked('quest',point['id']);assert p.data['tasks']==[] and len(p.packed)==0
    assert r.prep_btn.text().endswith('(0)')
    w.close()
print('Quest tree and live preparation UI OK')
