import os,tempfile,json
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from app import QApplication,Window,QuestStore,Preferences
from update_ui import UpdateService
from update_check import latest_release
from PySide6.QtCore import QObject,Signal,QTimer,QByteArray,Qt
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPlainTextEdit,QDialog
from theme import STYLE,palette

DATA=[{'tag_name':'v9.4.0','body':'Новая версия\n- Улучшения','prerelease':True,'assets':[{'name':'TarkovNavigator-Setup-v9.4.0.exe','state':'uploaded'}]}]
class FakeReply(QObject):
    finished=Signal()
    def __init__(self,parent,fail):
        super().__init__(parent);self.fail=fail
    def error(self):return QNetworkReply.TimeoutError if self.fail else QNetworkReply.NoError
    def errorString(self):return 'test timeout'
    def readAll(self):return QByteArray(json.dumps(DATA).encode())
    def abort(self):self.fail=True;self.finished.emit()

class FakeManager(QObject):
    def __init__(self,parent):super().__init__(parent);self.calls=0
    def get(self,_request):
        self.calls+=1;r=FakeReply(self,self.calls==1);QTimer.singleShot(0,r.finished.emit);return r

app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setPalette(palette())
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);w=Window(QuestStore(p/'quest_status.json'),Preferences(p/'settings.json'));w.show();w.activateWindow();app.processEvents()
    u=UpdateService(w);w.updates=u;u.manager=FakeManager(u);u.RETRY_DELAYS=(50,100)
    assert u.initial.interval()==750
    u.initial.setInterval(20);u.start();assert u.timer.isActive()
    # Startup check while a modal window is open: first request times out, retry succeeds.
    modal=QDialog(w);modal.setModal(True);modal.show();app.processEvents()
    QTest.qWait(250)
    assert u.manager.calls==2 and u.pending is not None and u.dialog is None
    assert u.failures==0 and not u.retry.isActive()
    # No manual check: pending update appears after returning to a Navigator-owned window.
    modal.close();w.open_maps();w.raid_window.activateWindow();QTest.qWait(100)
    assert u.dialog is not None and u.pending is None
    assert 'Новая версия' in u.dialog.findChild(QPlainTextEdit).toPlainText()
    out=os.environ.get('NAV_PREVIEWS')
    if out:Path(out).mkdir(parents=True,exist_ok=True);u.dialog.grab().save(str(Path(out)/'update.png'))
    u.dialog.skip_version();app.processEvents();assert w.prefs['skipped_update']=='v9.4.0'
    r=latest_release(DATA,'Artem877/TarkovNavigator')
    u.offer(r);assert u.pending is None
    # Manual check remains possible when automatic checks are disabled.
    w.prefs.save({'auto_update':False});u.start();assert not u.timer.isActive() and not u.initial.isActive() and not u.retry.isActive()
    u.offer(r,manual=True);u.start();w.activateWindow();QTest.qWait(100);assert u.dialog is not None
    u.dialog.reject();app.processEvents()
    w.prefs.save({'auto_update':True,'skipped_update':''});u.start()
    # An unrelated foreground window must not be interrupted.
    other=QDialog();other.show();other.activateWindow();app.processEvents()
    r2=latest_release([{**DATA[0],'tag_name':'v9.5.0'}],'Artem877/TarkovNavigator')
    u.offer(r2);QTest.qWait(50);assert u.dialog is None and u.pending==r2
    other.close();w.activateWindow();QTest.qWait(100);assert u.dialog is not None
    u.dialog.reject();app.processEvents();w.prefs.save({'auto_update':False});u.start();w.close()
print('Automatic startup check, network retry, deferred map popup, foreground guard, skip and opt-out OK')
