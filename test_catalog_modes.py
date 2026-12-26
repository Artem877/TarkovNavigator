import os,tempfile,unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from catalog_data import MODES,catalogue,maps_for,progress_name
from quest_model import QuestStore
from guide_model import GuideStore,render_guide
from settings_model import Preferences
class CatalogModes(unittest.TestCase):
    def test_complete_mode_sources_and_pins(self):
        distinct=set()
        for mode,count in [('regular',506),('pve',502),('pvp-season',465)]:
            data=catalogue(mode);quests={q['id']:q for q in data['catalog']['quests']}
            self.assertEqual(len(quests),count);self.assertEqual(set(quests),set(data['guides']));distinct.update(quests)
            for m in maps_for(mode)['maps']:
                for p in m['quests']:
                    self.assertIn(p['task'],quests);self.assertIn(m['id'],quests[p['task']]['geo'])
            shots=[s for g in data['guides'].values() for s in g['steps'] if s['kind']=='shoot']
            self.assertTrue(shots)
            for s in shots:
                self.assertIn('оружие:',s['text']);self.assertIn('локация:',s['text']);self.assertFalse('тип не указан' in s['text'])
        self.assertEqual(len(distinct),529)
    def test_combat_and_locations(self):
        data=catalogue('regular');w=next(q for q in data['catalog']['quests'] if q['en']=='The Tarkov Shooter - Part 2')
        g=data['guides'][w['id']];self.assertTrue(w['any_location'])
        self.assertIn('Попасть по цели',g['steps'][0]['text']);self.assertIn('Любая локация',g['steps'][0]['text'])
        self.assertTrue(any('не менее' in s['text'] or 'более' in s['text'] for s in g['steps']))
        self.assertIn('Показать все варианты',render_guide(g,None))
        self.assertIn('Винтовка',render_guide(g,None,expanded=True))
        self.assertTrue(any(q['arena'] and not q['any_location'] for q in data['catalog']['quests']))
    def test_mode_progress_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);prefs=Preferences(root/'settings.json');prefs.save({'game_mode':'pve'})
            pvp=QuestStore(root/progress_name('quest_status','regular'));pve=QuestStore(root/progress_name('quest_status','pve'),'pve')
            key=next(iter(pvp.by_id.keys() & pve.by_id.keys()))
            pvp.set_status(key,'active');self.assertEqual(pve.status(key),'new')
            pve.set_status(key,'done');self.assertEqual(QuestStore(pvp.path).status(key),'active')
            self.assertEqual(QuestStore(pve.path,'pve').status(key),'done')
            self.assertEqual(Preferences(prefs.path)['game_mode'],'pve')
            self.assertNotEqual(progress_name('raid_progress','pve'),progress_name('raid_progress','regular'))
if __name__=='__main__':unittest.main()
