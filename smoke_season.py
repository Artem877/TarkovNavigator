"""Offscreen interaction coverage: temporary tab, overlay, gallery and permanent content."""
import os,tempfile
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from app import QApplication,Window,QuestStore,Preferences
from PySide6.QtGui import QImage,QColor
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QInputDialog,QFileDialog,QMessageBox
from quest_photos import PhotoDialog,photos,append_section
from season_content import NEW_MAP_ID
import map_ui
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    p=Path(d);map_ui.PROFILE=p/'raid.json'
    store=QuestStore(p/'quests.json','pvp-season')
    with patch('season_content.active',return_value=True),patch('map_ui.season_active',return_value=True):
        w=Window(store,Preferences(p/'settings.json'));w.show();app.processEvents()
        assert w.season_page is not None and w.main_tabs.count()==2
        w.main_tabs.setCurrentWidget(w.season_page);w.open_card('navigator:1.4:cable')
        assert w.quest_page.current_id=='navigator:1.4:cable' and w.main_tabs.currentWidget() is w.quest_page
        w.open_maps();r=w.raid_window
        idx=next(i for i,m in enumerate(r.data['maps']) if m['key']=='customs')
        r.map_combo.setCurrentIndex(idx);r.season_layer.setChecked(True);app.processEvents()
        with patch.object(QInputDialog,'getText',return_value=('test doc',True)):
            r.add_document_pin(QPointF(120,120))
        assert len(r.doc_pins.rows)==1 and not r.checked and not r.route
        assert any(i.data(0)=='document' for i in r.view.scene_obj.items())
        r.season_layer.setChecked(False)
        assert not any(i.data(0)=='document' for i in r.view.scene_obj.items())
        r.map_combo.setCurrentIndex(r.map_combo.findData(NEW_MAP_ID));assert not r.m['spawns'] and not r._season_frame
        r.close()
        key='59689fbd86f7740d137ebfc4';q=store.by_id[key]
        img=QImage(100,50,QImage.Format_RGB32);img.fill(QColor('green'));file=p/'test.png';assert img.save(str(file))
        gallery=PhotoDialog(w,store,q)
        with patch.object(QFileDialog,'getOpenFileNames',return_value=([str(file)],'')):gallery.add()
        assert len(photos(store,q))==1 and 'file:' in append_section('<body></body>',store,q)
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):gallery.remove()
        assert not photos(store,q) and file.is_file()
        gallery.close()
    with patch('season_content.active',return_value=False),patch('map_ui.season_active',return_value=False):
        w.update_season_tab();assert w.season_page is None and w.main_tabs.count()==1
        assert 'navigator:1.4:trails' in store.by_id
    w.close()
print('Season tab, permanent quests, document overlay and local screenshots OK')
