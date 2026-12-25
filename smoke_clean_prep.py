import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from PySide6.QtCore import QUrl
from pathlib import Path
import map_ui
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    map_ui.PROFILE=Path(d)/'raid.json';w=Window(QuestStore(Path(d)/'quests.json'));w.show();app.processEvents()
    q=w.quest_page;key='5eda19f0edce541157209cee';q.select_quest(key)
    prep=q.objectives.toPlainText().split('Как выполнить')[0]
    assert 'Маркер MS2000 ×3' in prep and 'Санаторий' in prep and 'Причал' in prep
    qvar=next(k for k,g in q.guides.guides.items() if any(len(r['items'])>3 for r in g['prep']))
    q.select_quest(qvar);assert 'Показать все варианты' in q.objectives.toPlainText()
    q.guide_link(QUrl('navigator:prep-variants'));assert 'Свернуть варианты' in q.objectives.toPlainText()
    q.select_quest(key);assert not q.expanded_variants
    w.open_quest_map(next(iter(q.current()['geo'])),key);r=w.raid_window
    for goal in r.m['quests']:
        if goal['task']==key:r.marker_clicked('quest',goal['id'])
    r.open_preparation();p=r.prep_dialog;app.processEvents()
    row=p.tree.topLevelItem(0).child(0);assert row.text(1)=='Маркер MS2000' and row.text(2)=='3'
    p.tree.setCurrentItem(row);assert 'Санаторий' in p.details.toPlainText() and p.tree.isColumnHidden(4)
    p.copy_list();assert 'Маркер MS2000 · 3' in app.clipboard().text() and 'Причал' in app.clipboard().text()
    w.close()
print('Clean preparation UI OK')
