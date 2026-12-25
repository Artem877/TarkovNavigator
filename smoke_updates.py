import os,tempfile
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from app import QApplication,Window,QuestStore,Preferences
from update_ui import UpdateService,UpdateDialog
from update_check import latest_release
from PySide6.QtWidgets import QPlainTextEdit
from theme import STYLE,palette
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setPalette(palette())
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);w=Window(QuestStore(p/'quest_status.json'),Preferences(p/'settings.json'));w.show();app.processEvents()
    u=UpdateService(w);w.updates=u;u.start();assert u.timer.isActive()
    r=latest_release([{'tag_name':'v0.4.0','body':'Новая версия\n- Улучшения','prerelease':True,'assets':[{'name':'TarkovNavigator-Setup-v0.4.0.exe','state':'uploaded'}]}], 'Artem877/TarkovNavigator')
    u.pending=r
    with patch('update_ui.sys.platform','win32'):u.try_show()
    app.processEvents();assert u.dialog is not None
    assert 'Новая версия' in u.dialog.findChild(QPlainTextEdit).toPlainText()
    out=os.environ.get('NAV_PREVIEWS')
    if out:Path(out).mkdir(parents=True,exist_ok=True);u.dialog.grab().save(str(Path(out)/'update.png'))
    u.dialog.skip_version();app.processEvents();assert w.prefs['skipped_update']=='v0.4.0'
    w.prefs.save({'auto_update':False});u.start();assert not u.timer.isActive() and not u.initial.isActive()
    w.close()
print('Update popup, skip version, and opt-out OK')
