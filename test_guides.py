import unittest
from guide_model import GuideStore,item_locations,render_guide
from stash_snapshot import StashSnapshot,SnapshotItem
import tempfile,json
from pathlib import Path
class Guides(unittest.TestCase):
    def setUp(self):self.s=GuideStore()
    def test_coverage(self):
        self.assertEqual(len(self.s.guides),506)
        self.assertEqual(len(self.s.verified),27)
        self.assertTrue(set(self.s.verified)<=set(self.s.guides))
    def test_verified_modes(self):
        for mode,expected in [('regular',27),('pve',26),('pvp-season',27)]:
            s=GuideStore(mode);self.assertEqual(len(s.verified),expected)
            self.assertTrue(all(v['photos'] for v in s.verified.values()))
            text=render_guide(s.get('59689fbd86f7740d137ebfc4'),s.verified['59689fbd86f7740d137ebfc4'])
            self.assertIn('комнату 206',text);self.assertIn('найдено в рейде',text)
        self.assertNotIn('5a68663e86f774501078f78a',GuideStore('pve').verified)
    def test_nested_stash(self):
        g=self.s.get('5a68663e86f774501078f78a')
        key=g['prep'][0]['items'][0]
        p=StashSnapshot({'a':SnapshotItem('Рюкзак','root'),'b':SnapshotItem('Ключница','a'),'k':SnapshotItem(key,'b')})
        self.assertEqual(item_locations(p,[key]),[(key,'Основной схрон → Рюкзак → Ключница')])
        html=render_guide(g,self.s.verified['5a68663e86f774501078f78a'],p)
        self.assertIn('Рюкзак → Ключница',html)
        self.assertIn('подоконник',html)
        self.assertFalse(item_locations(p,['Другой ключ']))
    def test_handover_separate(self):
        g=self.s.get('657315ddab5a49b71f098853')
        self.assertFalse(g['prep'])
        self.assertTrue(g['handover'])
        self.assertEqual(g['handover'][0]['count'],3)
if __name__=='__main__':unittest.main(verbosity=2)
