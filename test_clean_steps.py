import unittest,json
from pathlib import Path
from guide_model import GuideStore,render_guide
from guide_display import clean_step,translate_places
class CleanSteps(unittest.TestCase):
    def setUp(self):self.guides=GuideStore()
    def test_screenshot(self):
        quests=json.loads(Path('quest_index.json').read_text(encoding='utf-8'))['quests']
        key=next(q['id'] for q in quests if 'Выгодная' in q['ru'] and 'сделка' in q['ru'])
        html=render_guide(self.guides.get(key),None)
        self.assertIn('ориентир: Берег — Болото',html)
        self.assertIn('статус: Выжил',html)
        self.assertNotIn('marathon Name',html)
        self.assertNotIn('Автоматическая памятка',html)
        self.assertNotIn('фактических полей API',html)
    def test_known_labels(self):
        self.assertEqual(translate_places('Берег / Swamp, Берег / East Wing и ещё 2 вариантов'),'Берег — Болото, Берег — Восточное крыло и ещё 2 вариантов')
        self.assertEqual(clean_step('Эвакуироваться ×1; указанный выход: EXFIL_Train; статус: Выжил, Пробежка, marathon Name','extract'),'Эвакуироваться ×1; выход: Бронепоезд; статус: Выжил, Пробежка')
        s=clean_step('Выполнить игровую цель по противникам ×2; тип цели: AnyPmc; зона попадания: QuestCondition/Elimination/Kill/BodyPart/Head; дистанция >= 40 м','shoot')
        self.assertIn('Устранить противников ×2',s);self.assertIn('цели: ЧВК',s);self.assertIn('зона попадания: голова',s);self.assertIn('не менее 40 м',s)
    def test_unknown_stays_unresolved(self):
        s=clean_step('Эвакуироваться ×1; указанный выход: UNKNOWN_123; статус: marathon Name','extract')
        self.assertIn('требуется определённый выход',s);self.assertIn('условие выхода — уточни',s)
        self.assertNotIn('UNKNOWN_123',s);self.assertNotIn('marathon Name',s)
    def test_verified_notes(self):
        for k,v in self.guides.verified.items():
            self.assertNotIn('API',render_guide(self.guides.get(k),v))
    def test_all_catalog(self):
        count=0
        for g in self.guides.guides.values():
            for s in g['steps']:
                t=clean_step(s['text'],s['kind'])
                self.assertNotIn('marathon Name',t)
                self.assertNotIn('QuestCondition/Elimination',t)
                self.assertNotIn('указанный выход:',t)
                self.assertNotIn('ориентир по карте:',t)
                self.assertNotIn('тип цели:',t)
                count+=1
        self.assertEqual(count,1424)
if __name__=='__main__':unittest.main()
