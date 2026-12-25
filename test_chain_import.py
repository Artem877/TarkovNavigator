import tempfile,unittest
from pathlib import Path
from quest_import import completion_candidates
from quest_model import QuestStore

class TestChainImport(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.store=QuestStore(Path(self.temp.name)/'quest_status.json')
        self.p={i:next(q['id'] for q in self.store.by_id.values() if q['ru']==f'Каратель. Часть {i}') for i in range(1,7)}
    def test_punisher(self):
        candidates,conflicts=completion_candidates(self.store.by_id,[self.p[4]],self.store.status)
        self.assertEqual(set(candidates),{self.p[1],self.p[2],self.p[3]})
        self.assertTrue(all(v['default'] for v in candidates.values()));self.assertFalse(conflicts)
        self.store.set_status(self.p[2],'active')
        self.store.set_statuses({**{k:'done' for k in candidates},self.p[4]:'active'})
        self.assertEqual(self.store.active_ids(),{self.p[4]})
        self.assertEqual(self.store.status(self.p[5]),'new')
    def test_conflict(self):
        candidates,conflicts=completion_candidates(self.store.by_id,[self.p[3],self.p[4]],self.store.status)
        self.assertEqual(conflicts,{self.p[3]});self.assertEqual(set(candidates),{self.p[1],self.p[2]})
    def test_existing_completed(self):
        self.store.set_status(self.p[2],'done');c,_=completion_candidates(self.store.by_id,[self.p[4]],self.store.status)
        self.assertEqual(set(c),{self.p[1],self.p[3]})
    def test_other_links_and_cycle(self):
        q={'x':{'en':'Another task','requirements':['a']},'a':{'en':'Series - Part 2','requirements':['b']},'b':{'en':'Series - Part 1','requirements':['a']}}
        c,_=completion_candidates(q,['x'],lambda _: 'new')
        self.assertEqual(set(c),{'a','b'});self.assertFalse(any(v['default'] for v in c.values()))
    def test_no_title_only(self):
        q={'a':{'en':'Series - Part 1'},'b':{'en':'Series - Part 2'}}
        self.assertEqual(completion_candidates(q,['b'],lambda _:'new'),({},set()))
    def test_confirmed_cross_chain(self):
        q={'a':{'en':'Alpha'},'b':{'en':'Beta','requirements':['a'],'completion_requirements':['a']}}
        c,_=completion_candidates(q,['b'],lambda _: 'new');self.assertTrue(c['a']['default'])
if __name__=='__main__':unittest.main()
