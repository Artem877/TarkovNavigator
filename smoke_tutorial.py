"""First-run, skip/replay, and bilingual tutorial UI without touching user data."""
import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from unittest.mock import patch
from app import QApplication,Window,QuestStore,Preferences
from theme import STYLE,palette
from i18n import set_language
from settings_ui import SettingsDialog
from tutorial_ui import TutorialDialog,STEPS
from PySide6.QtWidgets import QDialog
from PySide6.QtCore import QEvent,Qt
app=QApplication([]);app.setStyle('Fusion');app.setPalette(palette());app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    p=Path(d);prefs=Preferences(p/'settings.json');store=QuestStore(p/'quest_status.json')
    w=Window(store,prefs);w._tutorial_startup=True
    assert not prefs['tutorial_seen'];w.show();app.processEvents()
    assert w.tutorial_dialog is not None
    guide=w.tutorial_dialog
    assert guide.index==0 and guide.isVisible() and not guide.back.isEnabled()
    guide.next.click();assert guide.index==1 and not guide.image.pixmap.isNull()
    guide.back.click();assert guide.index==0
    guide.skip.click();app.processEvents()
    assert w.tutorial_dialog is None and Preferences(p/'settings.json')['tutorial_seen']
    w.maybe_show_tutorial();assert w.tutorial_dialog is None
    assert not (p/'quest_status.json').exists()
    # Settings menu replay; every bundled example is a valid pixmap.
    w.tutorial_action.trigger();app.processEvents()
    guide=w.tutorial_dialog
    for i in range(len(STEPS)):
        assert guide.index==i and not guide.image.pixmap.isNull()
        guide.next.click()
    assert guide.completed and w.tutorial_dialog is None
    # General Settings button also opens tutorial, preserving current settings widgets.
    settings=SettingsDialog(w);settings.show();app.processEvents()
    settings.scale.setValue(110);settings.tutorial_button.click();app.processEvents()
    assert w.tutorial_dialog.parent() is settings
    w.tutorial_dialog.reject();app.processEvents();assert settings.scale.value()==110
    settings.reject();w.close();app.processEvents()
    assert not (p/'quest_status.json').exists()
    # Closing via X/Escape counts as skip and older settings default to unseen.
    p2=p/'older_settings.json';p2.write_text('{"language":"en","opacity":95}',encoding='utf-8')
    other=Preferences(p2);assert not other['tutorial_seen'];set_language('en')
    w=Window(QuestStore(p/'other_quests.json'),other);w._tutorial_startup=True
    w.maybe_show_tutorial();assert w.tutorial_dialog is None # hidden / tray
    w.show();app.processEvents()
    guide=w.tutorial_dialog
    assert guide.windowTitle().startswith('Tutorial') and guide.next.text()=='Next'
    guide.advance();assert guide.title.text()=='Import quests from screenshots'
    guide.close();app.processEvents();assert other['tutorial_seen'] and other['opacity']==95
    w.close()
set_language('ru')
print('Tutorial: first run, navigation, skip, replay, screenshots, settings, English and no quest writes OK')
