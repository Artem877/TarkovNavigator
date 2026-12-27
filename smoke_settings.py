import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from unittest.mock import patch
from app import *
from i18n import set_language
from PySide6.QtWidgets import QTabWidget
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setPalette(palette())
with tempfile.TemporaryDirectory() as d:
    p=Path(d);prefs=Preferences(p/'settings.json')
    for lang in ['ru','en']:
        set_language(lang);prefs.save({'language':lang})
        w=Window(QuestStore(p/'quest_status.json'),prefs=prefs);w.show();app.processEvents()
        s=SettingsDialog(w);s.show();app.processEvents()
        assert s.windowTitle()==('Settings' if lang=='en' else 'Настройки')
        assert s.findChild(QTabWidget).count()==6
        assert not s.autostart.isEnabled()
        assert not s.close_tray.isEnabled()
        s.tray.setChecked(True);assert s.close_tray.isEnabled()
        s.close_tray.setChecked(True);s.save();assert prefs['close_to_tray']
        assert not w.hide_to_tray() # no real tray in headless mode
        about=AboutDialog(w);assert VERSION in about.findChild(QTextBrowser).toPlainText() or VERSION in ''.join(x.text() for x in about.findChildren(QLabel))
        about.close()
        if lang=='en':
            w.open_maps();w.open_tree();app.processEvents()
            assert 'Maps' in w.raid_window.windowTitle()
            assert w.quest_page.proxy.rowCount()==512
        prefs.save({'tray':False});w.close();app.processEvents()
print('Settings, English UI, and tray fallback OK')
