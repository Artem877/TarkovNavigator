"""Verify actual inline images and independent profiles, not merely HTML strings."""
import os,tempfile,unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from PySide6.QtWidgets import QApplication,QTextBrowser
from PySide6.QtGui import QImage,QTextDocument
from PySide6.QtCore import QUrl,QByteArray,QBuffer,QIODevice,QTimer
from quest_model import QuestStore
from guide_model import GuideStore,render_guide
from quest_photos import PhotoDialog,PhotoBrowser,section_html,import_photo,photos,folder,online_photos,decode_online_image
from i18n import set_language
from quest_ui import QuestPage
from quest_card_ui import QuestCardDialog
from catalog_data import maps_for
from landmark_source import parse_gallery,valid_page,MAX_IMAGES

def gallery_fixture(key,alt="Fixture entrance"):
    return ('<main><h1>Test quest</h1><h2>Picture guide</h2><div class="pg"><figure class="gd">'
            '<a href="/gorsel/b/a/ab/fixture-landmark.webp"><img src="/gorsel/k/a/ab/fixture-landmark.webp" alt="'+alt+'"></a>'
            '<figcaption>Test caption</figcaption></figure></div><p>Pictures: <a href="https://escapefromtarkov.fandom.com/wiki/Test">Escape from Tarkov Wiki</a>, CC BY-NC-SA.</p>'
            '<h2>Rewards</h2><a href="/#q='+key+'">Open</a></main>').encode()

class QuestPhotos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        # Never use the internet in tests; exercise actual async document replacement.
        self.requests=[]
        fixture=QImage(360,220,QImage.Format_RGB32);fixture.fill(0xff35b378)
        buf=QBuffer();buf.open(QIODevice.WriteOnly);self.assertTrue(fixture.save(buf,'WEBP'))
        self.fixture=decode_online_image(buf.data());self.assertFalse(self.fixture.isNull())
        def fake_begin(browser,key):
            self.requests.append(key)
            QTimer.singleShot(0,browser,lambda:browser._install(key,self.fixture))
        self.mock=patch.object(PhotoBrowser,'_begin',fake_begin);self.mock.start();self.addCleanup(self.mock.stop)
        source_mock=patch.object(PhotoBrowser,'_start_gallery',lambda self:None);source_mock.start();self.addCleanup(source_mock.stop)
    def test_online_previews_in_both_cards_without_local_files(self):
        key='59689fbd86f7740d137ebfc4'
        with tempfile.TemporaryDirectory() as d:
            store=QuestStore(Path(d)/'quest_status.json');g=GuideStore();q=store.by_id[key]
            entry=g.verified[key];urls=[x['url'] for x in online_photos(entry)]
            self.assertEqual(len(urls),3);self.assertFalse(photos(store,q))
            page=QuestPage(store);page.resize(1200,900);page.select_quest(key);page.show();self.app.processEvents()
            card=QuestCardDialog(key,store,g,{m['id']:m for m in maps_for()['maps']},None);card.show();self.app.processEvents()
            for widget in (page.objectives,card.objectives):
                self.assertIn('Дверь комнаты 206',widget.toPlainText())
                self.assertIn('Запасы воды внутри комнаты',widget.toPlainText())
                self.assertNotIn('Локальные скриншоты пока не добавлены',widget.toPlainText())
                for url in urls:
                    r=widget.document().resource(QTextDocument.ImageResource,QUrl(url));self.assertIsInstance(r,QImage)
                self.app.processEvents()
                for url in urls:
                    r=widget.document().resource(QTextDocument.ImageResource,QUrl(url))
                    self.assertEqual(r.pixelColor(0,0),self.fixture.pixelColor(0,0))
                self.assertIn('Asistarkov / Escape from Tarkov Wiki',widget.toPlainText())
                # Confirm actual color appears on screen when scrolled through the card.
                found=False;bar=widget.verticalScrollBar()
                for y in range(0,bar.maximum()+1,max(1,widget.viewport().height()//2)):
                    bar.setValue(y);self.app.processEvents();grab=widget.viewport().grab().toImage()
                    if any(abs(grab.pixelColor(x,z).red()-54)<12 and abs(grab.pixelColor(x,z).green()-179)<12 and abs(grab.pixelColor(x,z).blue()-121)<12 for z in range(8,grab.height(),12) for x in range(8,grab.width(),12)):
                        found=True;break
                self.assertTrue(found,'the loaded image must actually be painted in the card')
            self.assertTrue(set(urls)<=set(self.requests))
            page.guide_link(QUrl('navigator:online-photos'));self.app.processEvents()
            self.assertNotIn('Дверь комнаты 206',page.objectives.toPlainText());self.assertIn('Показать онлайн-фото',page.objectives.toPlainText())
            self.assertFalse(photos(store,q));self.assertFalse(store.path.exists());card.close();page.close()
    def test_online_allowlist_modes_failure_and_decode(self):
        g=GuideStore();entries=[v for v in g.verified.values() if online_photos(v)]
        self.assertEqual(len(entries),6);self.assertEqual(sum(len(online_photos(v)) for v in entries),18)
        key='59689fbd86f7740d137ebfc4';entry=g.verified[key];source=online_photos(entry)[0]
        for mode in ('regular','pve','pvp-season'):
            self.assertEqual(len(online_photos(GuideStore(mode).verified[key])),3)
        for url in ('http://asistarkov.com/gorsel/b/9/92/a.webp','https://asistarkov.com.evil.example/gorsel/b/9/92/a.webp','https://asistarkov.com/gorsel/b/9/92/a.webp?token=abc','https://user@asistarkov.com/gorsel/b/9/92/a.webp'):
            self.assertFalse(online_photos({'online_photos':[dict(source,url=url)]}))
        self.assertTrue(decode_online_image(QByteArray(b'not an image')).isNull())
        browser=PhotoBrowser();browser.set_online_sources(entry);url=QUrl(source['url'])
        browser._install(url.toString(),QImage());self.assertFalse(browser.loadResource(QTextDocument.ImageResource,url).isNull())
        browser.set_online_sources(None);self.assertTrue(browser.loadResource(QTextDocument.ImageResource,url).isNull())
        browser._install(url.toString(),self.fixture);self.assertFalse(browser._cache);browser.close()
    def test_mass_gallery_catalog_and_exact_identity(self):
        import json
        catalog=json.loads(Path(__file__).with_name('landmark_catalog.json').read_text(encoding='utf-8'))
        counts=[v['audited_count'] for v in catalog.values() if v['audited_count'] is not None]
        self.assertEqual((len(catalog),len(counts),sum(counts)),(225,202,1028))
        for mode,expected,confirmed in [('regular',219,196),('pve',222,199),('pvp-season',213,190)]:
            pages=GuideStore(mode).photo_pages
            self.assertEqual(len(pages),expected);self.assertEqual(sum(p['audited_count'] is not None for p in pages.values()),confirmed)
            self.assertTrue(all(k==v['id'] and valid_page(v['page']) for k,v in pages.items()))
        key='6179b3bdc7560e13d23eeb8d';page=GuideStore().photo_pages[key]['page'];data=gallery_fixture(key)
        images=parse_gallery(data,key,page);self.assertEqual(len(images),1)
        self.assertEqual(images[0]['preview'].split('/')[-1],'fixture-landmark.webp')
        self.assertIsNone(parse_gallery(data,'59689fbd86f7740d137ebfc4',page))
        self.assertIsNone(parse_gallery(data.replace(b'CC BY-NC-SA',b'No license'),key,page))
        self.assertIsNone(parse_gallery(data.replace(b'/gorsel/k/a/ab/fixture-landmark.webp',b'https://untrusted.example/x.webp'),key,page))
        self.assertIsNone(parse_gallery(data,key,'https://asistarkov.com.evil.example/en/quest/corporate-secrets/'))
        self.assertEqual(parse_gallery(f'<main><h2>Objectives</h2><a href="/#q={key}">Open</a></main>'.encode(),key,page),[])
        self.assertIsNone(parse_gallery(data.replace(b'/#q=',b'/#something='),key,page))
    def test_dynamic_gallery_painted_for_non_walkthrough_in_both_cards(self):
        key='6179b3bdc7560e13d23eeb8d';g=GuideStore();self.assertNotIn(key,g.verified)
        source=g.photo_pages[key];images=parse_gallery(gallery_fixture(key),key,source['page']);url=images[0]['preview']
        with tempfile.TemporaryDirectory() as d:
            store=QuestStore(Path(d)/'quest_status.json');q=store.by_id[key]
            page=QuestPage(store);page.resize(1200,900);page.select_quest(key);page.show();self.app.processEvents()
            card=QuestCardDialog(key,store,g,{m['id']:m for m in maps_for()['maps']},None);card.show();self.app.processEvents()
            for widget in (page.objectives,card.objectives):
                self.assertIn('Загрузка галереи',widget.toPlainText())
                current=widget._source;self.assertEqual(current,(key,source['page']))
                widget._store_gallery(('0'*24,source['page']),images);self.assertNotIn('Fixture entrance',widget.toPlainText())
                widget._store_gallery(current,images);self.app.processEvents()
                self.assertIn('Fixture entrance',widget.toPlainText())
                resource=widget.document().resource(QTextDocument.ImageResource,QUrl(url));self.app.processEvents()
                resource=widget.document().resource(QTextDocument.ImageResource,QUrl(url));self.assertIsInstance(resource,QImage);self.assertEqual(resource.pixelColor(0,0),self.fixture.pixelColor(0,0))
                bar=widget.verticalScrollBar();found=False
                for y in range(0,bar.maximum()+1,max(1,widget.viewport().height()//2)):
                    bar.setValue(y);self.app.processEvents();grab=widget.viewport().grab().toImage()
                    if any(abs(grab.pixelColor(x,z).red()-54)<12 and abs(grab.pixelColor(x,z).green()-179)<12 and abs(grab.pixelColor(x,z).blue()-121)<12 for z in range(8,grab.height(),12) for x in range(8,grab.width(),12)):
                        found=True;break
                self.assertTrue(found,'dynamic thumbnail must actually be rendered')
            self.assertIn(url,self.requests);self.assertFalse(store.path.exists());self.assertFalse(photos(store,q))
            card.guide_link(QUrl('navigator:online-photos'));self.assertNotIn('Fixture entrance',card.objectives.toPlainText());self.assertIsNone(card.objectives._source)
            card.close();page.close()
    def test_rate_limit_is_respected(self):
        from unittest.mock import Mock
        from PySide6.QtNetwork import QNetworkRequest,QNetworkReply
        import time
        browser=PhotoBrowser();reply=Mock();reply.attribute.return_value=429;reply.rawHeader.return_value=QByteArray(b'120');reply.error.return_value=QNetworkReply.UnknownContentError
        old=PhotoBrowser._cooldown_until
        try:
            self.assertFalse(browser._response(reply,1024));self.assertGreater(PhotoBrowser._cooldown_until,time.monotonic()+100)
            self.assertIsNone(browser._request('https://asistarkov.com/en/quest/corporate-secrets/',1024));self.assertIsNone(browser._manager)
        finally:PhotoBrowser._cooldown_until=old;browser.close()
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
