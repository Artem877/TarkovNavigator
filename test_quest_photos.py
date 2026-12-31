"""Verify actual inline images and independent profiles, not merely HTML strings."""
import os,tempfile,unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from PySide6.QtWidgets import QApplication,QTextBrowser
from PySide6.QtGui import QImage,QTextDocument
from PySide6.QtCore import QUrl
from quest_model import QuestStore
from guide_model import GuideStore,render_guide
from quest_photos import PhotoDialog,section_html,import_photo,photos,folder
from i18n import set_language
from quest_ui import QuestPage
from quest_card_ui import QuestCardDialog
from catalog_data import maps_for

class QuestPhotos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
    def test_import_inline_and_isolation(self):
        key='59689fbd86f7740d137ebfc4'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);store=QuestStore(root/'quest_status.json');q=store.by_id[key]
            season=QuestStore(root/'quest_status_untar-control.json','pvp-season')
            store.set_status(key,'active');original=store.path.read_bytes()
            g=GuideStore();entry=g.verified[key]
            self.assertIn('комната 206',section_html(store,q,entry))
            self.assertFalse(photos(store,q))
            path=root/'fixture.png';fixture=QImage(2000,1000,QImage.Format_RGB32);fixture.fill(0xff4286a2)
            self.assertTrue(fixture.save(str(path)));original_photo=path.read_bytes()
            p=import_photo(store,q,path)
            self.assertEqual(QImage(str(p)).width(),1600)
            p.with_suffix('.txt').write_text('Комната <206>',encoding='utf-8')
            markup=section_html(store,q,entry)
            self.assertIn('Комната &lt;206&gt;',markup)
            self.assertIn('navigator:photos',markup)
            browser=QTextBrowser();browser.setHtml(render_guide(g.get(key),entry,photo_section=markup));browser.show();self.app.processEvents()
            resource=browser.document().resource(QTextDocument.ImageResource,QUrl.fromLocalFile(str(p)))
            self.assertIsNotNone(resource)
            self.assertFalse(resource.isNull())
            self.assertEqual(len(photos(store,q)),1)
            self.assertFalse(photos(season,season.by_id[key]))
            self.assertEqual(season.status(key),'new')
            self.assertFalse(season.path.exists())
            self.assertEqual(store.path.read_bytes(),original)
            self.assertEqual(path.read_bytes(),original_photo)
            dialog=PhotoDialog(None,store,q,entry);dialog.show();self.app.processEvents()
            self.assertEqual(dialog.list.count(),1)
            self.assertFalse(dialog.preview.pixmap().isNull());dialog.close()
            page=QuestPage(store);page.select_quest(key);page.show();self.app.processEvents()
            self.assertIn('Комната <206>',page.objectives.toPlainText())
            maps={m['id']:m for m in maps_for()['maps']}
            card=QuestCardDialog(key,store,g,maps,None);card.show();self.app.processEvents()
            self.assertIn('Комната <206>',card.objectives.toPlainText());card.close();page.close();browser.close()
            set_language('en')
            try:self.assertIn('Landmark screenshots',section_html(store,q,entry))
            finally:set_language('ru')
            with self.assertRaises(ValueError):import_photo(store,q,root/'missing.png')
            self.assertEqual(len(photos(store,q)),1)
if __name__=='__main__':unittest.main()
