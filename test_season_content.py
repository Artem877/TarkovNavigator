import os,tempfile,unittest,json,gzip,math
from datetime import date
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from catalog_data import catalogue,maps_for
from season_content import *
from season_pins import DocumentPins,approximate_areas,unproject
from route_model import project
from quest_model import QuestStore
from guide_model import GuideStore,render_guide

class SeasonContentTest(unittest.TestCase):
    def test_calendar(self):
        self.assertFalse(active(date(2026,12,25)))
        self.assertTrue(active(START));self.assertTrue(active(END))
        self.assertFalse(active(date(2027,7,1)));self.assertEqual(remaining_days(END),0)
    def test_modes_and_graph(self):
        for mode,added in [('regular',6),('pve',6),(SEASON,10)]:
            data=catalogue(mode);quests={q['id']:q for q in data['catalog']['quests']}
            original=json.load(gzip.open(Path(__file__).with_name('quest_modes')/(mode+'.json.gz'),'rt',encoding='utf-8'))
            self.assertTrue(set(q['id'] for q in original['catalog']['quests'])<=set(quests))
            self.assertEqual(len([q for q in quests.values() if q.get('curated')]),added)
            self.assertTrue(all(r in quests for q in quests.values() if q.get('curated') for r in q['requirements']))
            self.assertEqual('navigator:1.4:peace' in quests, mode==SEASON)
            self.assertIn('navigator:1.4:trails',quests)
            self.assertEqual(quests['navigator:1.4:trails']['requirements'],['navigator:1.4:retreat'])
            self.assertIn(NEW_MAP_ID,data['catalog']['maps'])
            m=next(m for m in maps_for(mode)['maps'] if m['id']==NEW_MAP_ID)
            self.assertTrue(m['unmapped']);self.assertFalse(m['spawns'] or m['exits'] or m['quests'])
            for q in quests.values():
                if q.get('curated'):self.assertFalse(q['geo'])
    def test_future_api_dedup_and_progress_alias(self):
        data={'catalog':{'quests':[{'id':'real-api-id','en':'The Guiding Hand - Failed Retreat','ru':'Новый перевод'}],'maps':{}},'guides':{'real-api-id':{}}}
        supplement(data,'regular',{'maps':[]})
        self.assertEqual(data['catalog']['curated_aliases']['navigator:1.4:retreat'],'real-api-id')
        self.assertEqual(next(q for q in data['catalog']['quests'] if q['id']=='navigator:1.4:trails')['requirements'],['real-api-id'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'quest.json';p.write_text(json.dumps({'version':1,'statuses':{'navigator:1.4:retreat':'done'}}))
            with patch('quest_model.catalogue',return_value=data):
                self.assertEqual(QuestStore(p).status('real-api-id'),'done')
    def test_docs_and_map_areas(self):
        self.assertEqual(len(DOC_TYPES),8);self.assertEqual(len(documents_for('customs')),2)
        self.assertEqual(documents_for('ground-zero'),documents_for('ground-zero-21'))
        self.assertEqual(documents_for('factory'),documents_for('night-factory'))
        self.assertFalse(documents_for('end-of-the-line'))
        m=next(m for m in maps_for(SEASON)['maps'] if m['key']=='customs')
        self.assertEqual(len(approximate_areas(m,SEASON)),2);self.assertFalse(approximate_areas(m,'pve'))
        for angle in (0,90,180,270):
            x,y=project([12,0,-18],angle);self.assertEqual(unproject(x,y,angle),[12,0,-18])
    def test_private_document_pins(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pins.json';pins=DocumentPins(p)
            a=pins.add('customs','project docs',[12,0,14]);self.assertEqual(DocumentPins(p).for_map('customs'),[a])
            pins.remove(a['id']);self.assertFalse(DocumentPins(p).rows)
            p.write_text('broken');pins=DocumentPins(p)
            with self.assertRaises(OSError):pins.add('customs','foo',[1,0,1])
            self.assertEqual(p.read_text(),'broken')
    def test_guide_sources(self):
        for mode in ALL:
            g=GuideStore(mode);key='59689fbd86f7740d137ebfc4'
            self.assertIn('206',render_guide(g.get(key),g.verified[key]))
        g=GuideStore(SEASON);key='navigator:1.4:reroute'
        self.assertIn('Предварительные',render_guide(g.get(key),g.verified[key]))
if __name__=='__main__':unittest.main()
