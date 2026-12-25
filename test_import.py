import tempfile,unittest
from pathlib import Path
from quest_import import match_lines
from quest_model import QuestStore
from update_check import parse_repo,version_key
class TestImport(unittest.TestCase):
    def setUp(self):
        self.catalog={'a':{'ru':'Проверка грузов','en':'Checking Cargo'},'b':{'ru':'Проверка грузов 2','en':'Checking Cargo 2'},'c':{'ru':'Доставка из прошлого','en':'Delivery from the Past'},'d':{'ru':'Двойник','en':'Duplicate'},'e':{'ru':'Двойник','en':'Twin'}}
    def test_exact_and_fuzzy(self):
        r=match_lines('• Проверка грузов\nChecking Cargo 2\nДоставка из прошлога\nДвойник\nпрочее\nПроверка грузов',self.catalog)
        self.assertEqual([(k,t) for _,k,t in r],[('a','exact'),('b','exact'),('c','suggestion'),(None,'ambiguous'),(None,'unknown')])
    def test_parts(self):
        self.assertIsNone(match_lines('Checking Cargo 3',self.catalog)[0][1])
    def test_batch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'quest_status.json';s=QuestStore(p);a,b,c=list(s.by_id)[:3];signals=[];s.changed.connect(signals.append)
            s.set_status(c,'done');signals.clear()
            self.assertEqual(s.set_statuses({a:'active',b:'active'}),2);self.assertEqual(signals,['']);r=QuestStore(p);self.assertEqual(r.active_ids(),{a,b});self.assertEqual(r.status(c),'done')
            with self.assertRaises(ValueError):s.set_statuses({c:'active','missing':'active'})
            self.assertEqual(s.status(c),'done')
    def test_versions(self):
        self.assertEqual(parse_repo('https://github.com/user/repo/'),'user/repo');self.assertGreater(version_key('v0.2.10'),version_key('0.2.7'))
        for x in ['https://evil.test/repo','../../test','user/repo/other','user/repo?x=1']:
            with self.assertRaises(ValueError):parse_repo(x)
if __name__=='__main__':unittest.main()
