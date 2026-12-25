"""Lightweight in-app notifications; HTTPS metadata, user-approved browser download."""
import json,sys
from PySide6.QtCore import QObject,QTimer,QEvent,QUrl,Signal,Qt
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog,QLabel,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QPushButton,QApplication
from i18n import english
from theme import brand_header,app_icon
from settings_model import VERSION,OFFICIAL_REPO
from update_check import latest_release,version_key

def l(ru,en):return en if english() else ru

class UpdateDialog(QDialog):
    def __init__(self,parent,release):
        super().__init__(parent);self.release=release;self.skip=False
        self.setWindowIcon(app_icon());self.setWindowTitle(l('Обновление доступно','Update available'));self.resize(570,420)
        root=QVBoxLayout(self);root.setContentsMargins(20,20,20,20);root.setSpacing(12)
        root.addWidget(brand_header(l('Доступна новая версия','A new version is available'),'TARKOV NAVIGATOR'))
        label=QLabel(f'v{VERSION}  →  {release.tag}'+(' · beta' if release.beta else ''));label.setObjectName('heading');root.addWidget(label)
        message=QLabel(l('Прогресс и настройки хранятся отдельно. Скачай обновление и закрой Navigator перед установкой.','Progress and settings are stored separately. Download the update and close Navigator before installation.'));message.setWordWrap(True);root.addWidget(message)
        notes=QPlainTextEdit();notes.setReadOnly(True);notes.setPlainText(release.notes or l('Подробности на GitHub.','See GitHub for details.'));root.addWidget(notes,1)
        links=QHBoxLayout();root.addLayout(links)
        page=QPushButton(l('Страница релиза','Release page'));page.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(release.url)));links.addWidget(page)
        if release.installer and sys.platform=='win32':
            b=QPushButton(l('Скачать установщик','Download installer'));b.setObjectName('primary');b.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(release.installer)));links.addWidget(b)
        links.addStretch()
        bottom=QHBoxLayout();root.addLayout(bottom)
        skip=QPushButton(l('Пропустить эту версию','Skip this version'));skip.clicked.connect(self.skip_version);bottom.addWidget(skip);bottom.addStretch()
        later=QPushButton(l('Позже','Later'));later.clicked.connect(self.reject);bottom.addWidget(later)
    def skip_version(self):self.skip=True;self.accept()

class UpdateService(QObject):
    completed=Signal(str)
    def __init__(self,window):
        super().__init__(window);self.window=window;self.prefs=window.prefs;self.reply=None;self.manager=None;self.pending=None;self.dialog=None;self.shown=set();self.manual=False
        self.timer=QTimer(self);self.timer.setInterval(6*60*60*1000);self.timer.timeout.connect(self.check)
        self.initial=QTimer(self);self.initial.setSingleShot(True);self.initial.setInterval(5000);self.initial.timeout.connect(self.check)
        window.installEventFilter(self)
    def start(self):
        if self.prefs['auto_update']:
            if not self.timer.isActive():self.initial.start();self.timer.start()
        else:
            self.initial.stop();self.timer.stop();self.pending=None
            if self.reply is not None and not self.manual:self.reply.abort()
    def check(self,manual=False):
        if self.reply is not None:return
        if not manual and not self.prefs['auto_update']:return
        self.manual=manual
        if self.manager is None:self.manager=QNetworkAccessManager(self)
        req=QNetworkRequest(QUrl('https://api.github.com/repos/'+OFFICIAL_REPO+'/releases?per_page=30'))
        req.setRawHeader(b'Accept',b'application/vnd.github+json');req.setRawHeader(b'User-Agent',b'TarkovNavigator');req.setTransferTimeout(10000);req.setAttribute(QNetworkRequest.RedirectPolicyAttribute,QNetworkRequest.ManualRedirectPolicy)
        self.reply=self.manager.get(req);self.reply.finished.connect(self.finished)
    def finished(self):
        reply=self.reply;self.reply=None
        try:
            if reply.error()!=QNetworkReply.NoError:raise ValueError(reply.errorString())
            release=latest_release(json.loads(bytes(reply.readAll())),OFFICIAL_REPO,self.prefs['include_beta'])
            if version_key(release.tag)<=version_key(VERSION):
                if self.manual:self.completed.emit(l('Установлена актуальная версия.','You are up to date.'))
                return
            if self.manual or (release.tag!=self.prefs['skipped_update'] and release.tag not in self.shown and self.prefs['auto_update']):
                self.pending=release;self.try_show()
            if self.manual:self.completed.emit(l(f'Доступна версия {release.tag}.',f'Version {release.tag} is available.'))
        except (ValueError,TypeError,KeyError) as e:
            if self.manual:self.completed.emit(l('Не удалось проверить обновления: ','Could not check updates: ')+str(e))
        finally:reply.deleteLater()
    def eventFilter(self,obj,event):
        if event.type() in (QEvent.WindowActivate,QEvent.Show):QTimer.singleShot(0,self.try_show)
        return False
    def try_show(self):
        # Never steal focus from the game, a hidden tray or a modal settings window.
        if not self.pending or self.dialog or not self.window.isVisible() or self.window.isMinimized() or not self.window.isActiveWindow() or QApplication.activeModalWidget():return
        release=self.pending;self.pending=None;self.shown.add(release.tag)
        self.dialog=UpdateDialog(self.window,release);self.dialog.setAttribute(Qt.WA_DeleteOnClose);self.dialog.finished.connect(self.dialog_closed);self.dialog.open()
    def dialog_closed(self,*_):
        if self.dialog and self.dialog.skip:
            try:self.prefs.save({'skipped_update':self.dialog.release.tag})
            except OSError:pass
        self.dialog=None
