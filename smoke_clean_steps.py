import tempfile,os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import *
from pathlib import Path
app=QApplication([]);app.setStyle('Fusion');app.setPalette(palette());app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    w=Window(QuestStore(Path(d)/'quests.json'));w.show();app.processEvents()
    key=next(q['id'] for q in w.quest_store.by_id.values() if 'Выгодная' in q['ru'] and 'сделка' in q['ru'])
    w.quest_page.select_quest(key)
    def check(text):
        assert 'ориентир: Берег — Болото' in text and 'статус: Выжил' in text
        assert 'Автоматическая памятка' not in text and 'marathon Name' not in text and 'Swamp' not in text
    check(w.quest_page.objectives.toPlainText())
    w.open_tree(key);card=w.tree_window.open_popup(key);app.processEvents()
    check(card.objectives.toPlainText())
    w.close()
print('Clean quest steps in catalog and popup OK')
