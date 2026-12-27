import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile,unittest,json
from pathlib import Path
from quest_model import *
from PySide6.QtWidgets import QApplication
class Quests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'statuses.json';self.store=QuestStore(self.path)
    def tearDown(self):self.tmp.cleanup()
    def test_catalogue(self):
        self.assertEqual(len(self.store.by_id),512)
        self.assertEqual(sum(bool(q['geo']) for q in self.store.by_id.values()),235)
        self.assertEqual(sum(not q['geo'] for q in self.store.by_id.values()),277)
        m=json.loads((BASE/'map_index.json').read_text(encoding='utf-8'))
        for loc in m['maps']:
            for q in loc['quests']:self.assertIn(q['task'],self.store.by_id)
    def test_search(self):
        q=next(q for q in self.store.by_id.values() if q['en']=='Ice Cream Cones')
        self.assertTrue(matches('ice cream',q['en'],q['ru']))
        self.assertTrue(matches('РОЖКИ мороженого',q['en'],q['ru']))
        self.assertFalse(matches('нет такого',q['en'],q['ru']))
        self.assertTrue(matches('все', 'Всё тайное'))
    def test_save_reload(self):
        key=next(iter(self.store.by_id))
        self.store.set_status(key,'active');self.assertEqual(QuestStore(self.path).active_ids(),{key})
        self.store.set_status(key,'done');self.assertEqual(QuestStore(self.path).status(key),'done')
        self.store.set_status(key,'new');self.assertEqual(QuestStore(self.path).status(key),'new')
    def test_bad_status(self):
        key=next(iter(self.store.by_id))
        with self.assertRaises(ValueError):self.store.set_status(key,'invalid')
    def test_corrupt_file_preserved(self):
        self.path.write_text('broken')
        store=QuestStore(self.path)
        with self.assertRaises(OSError):store.set_status(next(iter(store.by_id)),'active')
        self.assertEqual(self.path.read_text(),'broken')
if __name__=='__main__':
    app=QApplication([]);unittest.main(verbosity=2)
