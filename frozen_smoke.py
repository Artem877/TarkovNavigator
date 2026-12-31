"""Exercise the packaged application without touching the actual profile."""
import tempfile,sys
from pathlib import Path

def run():
    from app import QApplication,Window,QuestStore,Preferences
    from theme import app_icon,STYLE,palette
    from update_ui import UpdateDialog
    from update_check import latest_release
    import map_ui
    app=QApplication([]);app.setStyle('Fusion');app.setPalette(palette());app.setStyleSheet(STYLE)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);map_ui.PROFILE=p/'raid.json'
        w=Window(QuestStore(p/'quest_status.json'),Preferences(p/'settings.json'));w.show();app.processEvents()
        assert len(w.quest_store.by_id)==506 and not app_icon().isNull()
        from catalog_data import catalogue
        assert len(catalogue('pve')['catalog']['quests'])==502 and len(catalogue('pvp-season')['catalog']['quests'])==465
        w.profile_tabs.setCurrentIndex(1);app.processEvents()
        assert w.quest_store is w.untar_store and len(w.quest_store.by_id)==465 and not w.quest_store.statuses
        w.open_maps();app.processEvents();assert w.raid_window.profile==p/'raid_progress_untar-control.json'
        w.profile_tabs.setCurrentIndex(0);app.processEvents();assert w.quest_store is w.main_quest_store and w.raid_window is None
        w.open_maps();app.processEvents();assert w.raid_window is not None
        w.open_tree();app.processEvents();assert w.tree_window is not None
        assert Path(__file__).with_name('windows_ocr.ps1').is_file()
        from tutorial_ui import STEPS
        guide=w.open_tutorial();app.processEvents()
        for i in range(len(STEPS)):
            assert guide.index==i and not guide.image.pixmap.isNull()
            guide.advance()
        assert w.prefs['tutorial_seen'] and w.tutorial_dialog is None
        from PySide6.QtGui import QImageReader
        formats={bytes(x).decode() for x in QImageReader.supportedImageFormats()}
        assert {'png','jpeg','webp'}.issubset(formats),formats
        # Verify the packaged online-image stack without external network access.
        from PySide6.QtNetwork import QSslSocket
        from PySide6.QtCore import QBuffer,QIODevice,QUrl
        from PySide6.QtGui import QImage,QTextDocument
        from quest_photos import PhotoBrowser,online_photos,decode_online_image
        from guide_model import GuideStore
        if sys.platform=='win32':assert QSslSocket.supportsSsl(),QSslSocket.availableBackends()
        guide_store=GuideStore();assert len(guide_store.photo_pages)==219 and sum(x['audited_count'] is not None for x in guide_store.photo_pages.values())==196
        entry=guide_store.verified['59689fbd86f7740d137ebfc4'];sources=online_photos(entry);assert len(sources)==3
        fixture=QImage(360,220,QImage.Format_RGB32);fixture.fill(0xff35b378)
        buf=QBuffer();buf.open(QIODevice.WriteOnly);assert fixture.save(buf,'WEBP')
        preview=decode_online_image(buf.data());assert not preview.isNull()
        browser=PhotoBrowser();browser.set_online_sources(entry);url=sources[0]['url'];browser._install(url,preview)
        browser.setHtml(f'<img width="360" src="{url}">');browser.show();app.processEvents()
        loaded=browser.document().resource(QTextDocument.ImageResource,QUrl(url));assert not loaded.isNull() and loaded.pixelColor(0,0)==preview.pixelColor(0,0)
        browser.close()
        if getattr(sys,'frozen',False):
            assert (Path(sys.executable).parent/'LEGAL.md').is_file()
            assert (Path(sys.executable).parent/'licenses'/'runtime-manifest.json').is_file()
        r=latest_release([{'tag_name':'v9.0.0'}],'Artem877/TarkovNavigator');dialog=UpdateDialog(w,r);dialog.show();app.processEvents();dialog.close();w.close()
    return 0
