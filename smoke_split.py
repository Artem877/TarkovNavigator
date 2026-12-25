import os,tempfile,json,sys
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
app=QApplication([]);app.setApplicationName('TarkovStashOptimizer');app.setStyle('Fusion');app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    w=Window(QuestStore(Path(d)/'quests.json'));w.show();app.processEvents()
    assert w.quest_page.proxy.rowCount()==506 and w.snapshot is None
    assert 'model' not in sys.modules and 'capture_ui' not in sys.modules and 'map_ui' not in sys.modules
    p=Path(d)/'stash.json';p.write_text(json.dumps({'version':1,'grids':{'root':{}},'items':{'key':{'id':'key','name':'Ключ','parent':'root','category':'Прочее'}}}),encoding='utf-8')
    assert w.load_snapshot(p) and len(w.snapshot.items)==1
    w.disconnect_snapshot();assert w.snapshot is None
    w.close()
print('Independent Navigator UI OK')
