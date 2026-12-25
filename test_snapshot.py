import os,json,tempfile,unittest
from pathlib import Path
from stash_snapshot import StashSnapshot
from guide_model import GuideStore,item_locations,render_guide
from spawn_groups import groups
class Snapshots(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'stash.json'
            data={'version':1,'grids':{'root':{},'backpack':{}},'items':{'backpack':{'id':'backpack','name':'Рюкзак','parent':'root','category':'Контейнер'},'key':{'id':'key','name':'Ключ','parent':'backpack','category':'Прочее'}},'screenshots':{'root':['not decoded']}}
            p.write_text(json.dumps(data),encoding='utf-8');before=p.read_bytes()
            snapshot=StashSnapshot.load(p)
            self.assertEqual(item_locations(snapshot,['Ключ']),[('Ключ','Основной схрон → Рюкзак')])
            self.assertEqual(p.read_bytes(),before)
            data['items']['backpack']['parent']='backpack';p.write_text(json.dumps(data),encoding='utf-8')
            with self.assertRaises(ValueError):StashSnapshot.load(p)
    def test_no_snapshot(self):
        g=GuideStore().get('5a68663e86f774501078f78a')
        text=render_guide(g,None)
        self.assertNotIn('Проверка запасов отключена',text)
        self.assertNotIn('не найдено',text)
    def test_spawn_groups(self):
        for m in json.loads(Path('map_index.json').read_text())['maps']:
            raw=[p for p in m['spawns'] if 'pmc' in p['sides'] or 'all' in p['sides']]
            gs=groups(raw,m['key'])
            self.assertCountEqual([p['id'] for g in gs for p in g['members']],[p['id'] for p in raw])
            if m['key']=='shoreline':self.assertEqual((len(raw),len(gs)),(130,28))
if __name__=='__main__':unittest.main(verbosity=2)
