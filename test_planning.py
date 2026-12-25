import unittest,json
from pathlib import Path
from types import SimpleNamespace
from quest_graph import QuestGraph
from prep_model import checklist,quantity
from guide_model import GuideStore
class Planning(unittest.TestCase):
    def setUp(self):
        q=json.loads(Path('quest_index.json').read_text(encoding='utf-8'));self.store=SimpleNamespace(by_id={x['id']:x for x in q['quests']});self.guides=GuideStore()
    def test_graph(self):
        graph=QuestGraph(self.store.by_id)
        for key in self.store.by_id:
            levels,edges=graph.focus(key)
            self.assertEqual(levels[key],0)
            for a,b in edges:self.assertLess(levels[a],levels[b])
            self.assertEqual(set(levels),{key}|graph.reachable(key,graph.parents)|graph.reachable(key,graph.children))
    def test_checklist_aggregation(self):
        def row(kind,items,count,note='Берег',optional=False):return dict(kind=kind,items=items,count=count,note=note,optional=optional)
        guides=SimpleNamespace(get=lambda k: {'prep':[
            row('Маркер / устройство',['Маркер'],1),row('Маркер / устройство',['Маркер'],1),
            row('Маркер / устройство',['Маркер'],5,'Таможня'),
            row('Ключи',['Ключ'],None),row('Ключи',['Ключ'],None),
            row('Оружие по условию',['Оружие A','Оружие B'],None,''),
            row('Маркер / устройство',['Маркер'],1,'Берег',True)] if k=='a' else [
            row('Маркер / устройство',['Маркер'],1),row('Ключи',['Ключ'],None)],
            'gather':[row('Найти',['Папка'],1)],'handover':[]})
        store=SimpleNamespace(by_id={'a':{'ru':'Первый'},'b':{'ru':'Второй'}})
        d=checklist([{'task':'a'},{'task':'a'},{'task':'b'}],'Берег',{'Берег','Таможня'},store,guides)
        self.assertEqual(len(d['tasks']),2);self.assertEqual(d['excluded'],1);self.assertEqual(len(d['after']),2)
        marker=next(r for r in d['rows'] if r['group']=='Расходуемые предметы')
        self.assertEqual(quantity(marker),'3');self.assertEqual(marker['sources'],('a','b'))
        key=next(r for r in d['rows'] if r['kind']=='Ключи');self.assertEqual(quantity(key),'1*')
        self.assertEqual(quantity(next(r for r in d['rows'] if r['kind']=='Оружие по условию')),'Уточнить')
        self.assertEqual(quantity(next(r for r in d['rows'] if r['optional'])),'1')
    def test_real_combined_markers(self):
        a='5eda19f0edce541157209cee';b='5a68661a86f774500f48afb0'
        d=checklist([{'task':a},{'task':a},{'task':b}],'Берег',{'Берег','Лес'},self.store,self.guides)
        marker=next(r for r in d['rows'] if r['items']==('Маркер MS2000',) and not r['optional'])
        self.assertEqual(quantity(marker),'7')
        self.assertEqual(len(marker['sources']),2)
    def test_real_quest_and_empty(self):
        key='5a68663e86f774501078f78a'
        d=checklist([{'task':key},{'task':key}],'Берег',{'Берег','Лес'},self.store,self.guides)
        self.assertEqual(len(d['tasks']),1)
        self.assertTrue(any('306' in ' '.join(r['items']) for r in d['rows']))
        self.assertFalse(checklist([],'Берег',{'Берег'},self.store,self.guides)['rows'])
if __name__=='__main__':unittest.main(verbosity=2)
