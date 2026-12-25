import unittest,json
from pathlib import Path
from guide_model import GuideStore,render_guide
from prep_display import card_rows,landmarks
from prep_model import checklist,quantity
from types import SimpleNamespace
class PrepDisplay(unittest.TestCase):
    def setUp(self):
        self.guides=GuideStore()
        data=json.loads(Path('quest_index.json').read_text(encoding='utf-8'))
        self.names=set(data['maps'].values());self.store=SimpleNamespace(by_id={q['id']:q for q in data['quests']})
        self.maps=json.loads(Path('map_index.json').read_text(encoding='utf-8'))['maps']
    def test_anesthesia(self):
        key='5eda19f0edce541157209cee';g=self.guides.get(key)
        rows=card_rows(g['prep'],self.names)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['count'],3)
        m=next(m for m in self.maps if m['key']=='shoreline')
        goals=[p for p in m['quests'] if p['task']==key]
        places=landmarks(goals)
        self.assertEqual(set(landmarks(goals,None)),{'Санаторий','Коттеджи','Причал'})
        prep=render_guide(g,None,map_names=self.names,orientations={'Берег':places}).split('Как выполнить')[0]
        self.assertEqual(prep.count('Маркер MS2000'),1);self.assertIn('×3',prep)
        self.assertIn('Санаторий',prep);self.assertNotIn('Проверка запасов',prep)
        result=checklist(goals,'Берег',self.names,self.store,self.guides)
        self.assertEqual(quantity(result['rows'][0]),'3')
        self.assertEqual(result['orientations'][key],landmarks(goals,None))
    def test_map_scope_optional_and_notes(self):
        def row(note,opt=False):return dict(kind='Предмет для закладки',items=['Камера'],count=1,note=note,optional=opt)
        rows=card_rows([row('Берег'),row('Лес'),row('Берег',True),row('Берег; требуется статус «найдено в рейде»')],self.names)
        self.assertEqual(len(rows),4);self.assertTrue(rows[-1]['fir'])
        self.assertEqual(rows[1]['maps'],('Лес',))
    def test_variants(self):
        g={'prep':[dict(kind='Ключи',items=['А','Б','В','Г'],count=None,note='Берег · СЛУЖЕБНОЕ ПОЛЕ',optional=False)],'handover':[],'gather':[],'steps':[]}
        text=render_guide(g,None,map_names=self.names)
        self.assertIn('(+2 вариантов)',text);self.assertIn('navigator:prep-variants',text)
        self.assertNotIn('СЛУЖЕБНОЕ ПОЛЕ',text)
        self.assertIn('А, Б, В, Г',render_guide(g,None,map_names=self.names,expanded=True))
    def test_no_invented_landmark(self):
        self.assertEqual(landmarks([{'landmark':''},{}]),'')
        self.assertEqual(landmarks([{'landmark':'Resort'},{'landmark':'Resort'}]),'Санаторий')
    def test_entire_catalog(self):
        for g in self.guides.guides.values():
            text=render_guide(g,None,map_names=self.names).split('Как выполнить')[0]
            self.assertNotIn('Проверь сочетание, варианты и дополнительные условия.',text)
            self.assertNotIn('проверь, какие двери нужны',text)
if __name__=='__main__':unittest.main()
