"""Lightweight in-app notifications; HTTPS metadata, user-approved browser download."""
import json,sys,os,shutil,tempfile,subprocess,threading
from pathlib import Path
from PySide6.QtCore import QObject,QTimer,QEvent,QUrl,Signal,Qt,QThread
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog,QLabel,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QPushButton,QApplication,QProgressBar,QMessageBox
from i18n import english
from theme import brand_header,app_icon
from settings_model import VERSION,OFFICIAL_REPO
from update_check import latest_release,version_key
from update_bundle import MANIFEST,HELPER,read_manifest
from update_download import prepare

def l(ru,en):return en if english() else ru

class DownloadThread(QThread):
    progress=Signal(object,object);ready=Signal(object);failed=Signal(str)
    def __init__(self,release,root,work,parent):
        super().__init__(parent);self.release=release;self.root=root;self.work=work;self.cancel=threading.Event()
    def run(self):
        try:self.ready.emit(prepare(self.release,self.root,self.work,self.cancel,self.progress.emit))
        except Exception as e:self.failed.emit(str(e))

class UpdateDialog(QDialog):
    def __init__(self,parent,release):
        super().__init__(parent);self.release=release;self.skip=False;self.worker=None;self.work=None;self.verified=None
        self.setWindowIcon(app_icon());self.setWindowTitle(l('Обновление доступно','Update available'));self.resize(570,420)
        root=QVBoxLayout(self);root.setContentsMargins(20,20,20,20);root.setSpacing(12)
        root.addWidget(brand_header(l('Доступна новая версия','A new version is available'),'TARKOV NAVIGATOR'))
        label=QLabel(f'v{VERSION}  →  {release.tag}'+(' · beta' if release.beta else ''));label.setObjectName('heading');root.addWidget(label)
        message=QLabel(l('Прогресс и настройки хранятся отдельно. Встроенное обновление проверяет файлы и перезапускает Navigator.','Progress and settings are stored separately. In-app updates verify files and restart Navigator.'));message.setWordWrap(True);root.addWidget(message)
        notes=QPlainTextEdit();notes.setReadOnly(True);notes.setPlainText(release.notes or l('Подробности на GitHub.','See GitHub for details.'));root.addWidget(notes,1)
        links=QHBoxLayout();root.addLayout(links)
        page=QPushButton(l('Страница релиза','Release page'));page.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(release.url)));links.addWidget(page)
        self.root_dir=Path(sys.executable).resolve().parent
        v='.'.join(map(str,version_key(release.tag)))
        self.in_app=(sys.platform=='win32' and getattr(sys,'frozen',False) and (self.root_dir/MANIFEST).is_file() and (self.root_dir/HELPER).is_file() and all(x in release.assets for x in ('SHA256SUMS.txt',f'TarkovNavigator-Manifest-v{v}.json',f'TarkovNavigator-Update-v{v}.zip')))
        if self.in_app:
            self.update_button=QPushButton(l('Обновить в приложении','Update in app'));self.update_button.setObjectName('primary');self.update_button.clicked.connect(self.begin_or_apply);links.addWidget(self.update_button)
        elif release.installer and sys.platform=='win32':
            b=QPushButton(l('Скачать установщик','Download installer'));b.setObjectName('primary');b.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(release.installer)));links.addWidget(b)
        links.addStretch()
        self.progress=QProgressBar();self.progress.setRange(0,100);self.progress.hide();root.addWidget(self.progress)
        self.status=QLabel('');self.status.setWordWrap(True);root.addWidget(self.status)
        bottom=QHBoxLayout();root.addLayout(bottom)
        self.skip_button=QPushButton(l('Пропустить эту версию','Skip this version'));self.skip_button.clicked.connect(self.skip_version);bottom.addWidget(self.skip_button);bottom.addStretch()
        self.later=QPushButton(l('Позже','Later'));self.later.clicked.connect(self.reject);bottom.addWidget(self.later)
    def skip_version(self):self.skip=True;self.accept()
    def begin_or_apply(self):
        if self.verified:
            # Run a copy of the bundled updater outside the installed directory, never a downloaded helper.
            try:
                helper=self.work/HELPER;shutil.copy2(self.root_dir/HELPER,helper)
                _,manifest_sha,archive_sha=self.verified
                env=os.environ.copy();env['PYINSTALLER_RESET_ENVIRONMENT']='1'
                subprocess.Popen([str(helper),'--root',str(self.root_dir),'--work',str(self.work),'--pid',str(os.getpid()),'--manifest-sha',manifest_sha,'--archive-sha',archive_sha],cwd=str(self.work),env=env)
            except OSError as e:self.status.setText(str(e));return
            window=self.parentWidget();self.work=None;self.accept();window.exit_app();return
        if self.worker and self.worker.isRunning():return
        try:
            current=read_manifest(self.root_dir/MANIFEST)
            if version_key(current['version'])!=version_key(VERSION):raise ValueError('Local manifest does not match app version')
            base=Path(os.environ.get('LOCALAPPDATA',tempfile.gettempdir()))/'TarkovNavigator-updates';base.mkdir(parents=True,exist_ok=True)
            for previous in base.iterdir():
                if previous.is_dir() and previous.name.startswith('update-') and (previous/'success').is_file():shutil.rmtree(previous,ignore_errors=True)
            self.work=Path(tempfile.mkdtemp(prefix='update-',dir=base))
        except (OSError,ValueError) as e:self.status.setText(str(e));return
        self.worker=DownloadThread(self.release,self.root_dir,self.work,self);self.worker.progress.connect(self.on_progress);self.worker.ready.connect(self.on_ready);self.worker.failed.connect(self.on_fail)
        self.worker.finished.connect(self.download_finished);self.update_button.setEnabled(False);self.skip_button.setEnabled(False);self.later.setText(l('Отменить','Cancel'));self.progress.show();self.progress.setRange(0,0);self.status.setText(l('Скачивание и проверка файлов…','Downloading and verifying files…'));self.worker.start()
    def on_progress(self,n,total):
        if total:self.progress.setRange(0,100);self.progress.setValue(min(100,int(100*n/total)))
        self.status.setText(l(f'Загружено {n/1048576:.1f} МБ',f'Downloaded {n/1048576:.1f} MB'))
    def on_ready(self,result):
        self.verified=result;self.progress.setRange(0,100);self.progress.setValue(100);self.status.setText(l('Файлы проверены. Можно установить и перезапустить.','Files verified. Ready to install and restart.'));self.update_button.setText(l('Установить и перезапустить','Install and restart'))
    def on_fail(self,error):
        self.status.setText(l('Обновление не применено: ','Update not applied: ')+error);self.progress.hide()
        if self.work:shutil.rmtree(self.work,ignore_errors=True);self.work=None
    def download_finished(self):
        self.update_button.setEnabled(True);self.skip_button.setEnabled(True);self.later.setEnabled(True);self.later.setText(l('Позже','Later'))
    def reject(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel.set();self.later.setEnabled(False);self.status.setText(l('Отмена загрузки…','Cancelling download…'));return
        if self.work:shutil.rmtree(self.work,ignore_errors=True);self.work=None
        super().reject()
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():self.reject();event.ignore();return
        if self.work:shutil.rmtree(self.work,ignore_errors=True);self.work=None
        super().closeEvent(event)

class UpdateService(QObject):
    completed=Signal(str)
    RETRY_DELAYS=(30_000,120_000)
    def __init__(self,window):
        super().__init__(window);self.window=window;self.prefs=window.prefs;self.reply=None;self.manager=None;self.pending=None;self.pending_manual=False;self.dialog=None;self.shown=set();self.manual=False;self.failures=0
        self.timer=QTimer(self);self.timer.setInterval(6*60*60*1000);self.timer.timeout.connect(self.periodic_check)
        self.initial=QTimer(self);self.initial.setSingleShot(True);self.initial.setInterval(750);self.initial.timeout.connect(self.check)
        self.retry=QTimer(self);self.retry.setSingleShot(True);self.retry.timeout.connect(self.check)
        self.presentation=QTimer(self);self.presentation.setSingleShot(True);self.presentation.setInterval(0);self.presentation.timeout.connect(self.try_show)
        app=QApplication.instance()
        app.installEventFilter(self)
        app.applicationStateChanged.connect(self.schedule_show)
    def start(self):
        if self.prefs['auto_update']:
            if not self.timer.isActive():self.failures=0;self.initial.start();self.timer.start()
        else:
            self.initial.stop();self.timer.stop();self.retry.stop();self.failures=0
            if not self.pending_manual:self.pending=None
            if self.reply is not None and not self.manual:self.reply.abort()
        self.schedule_show()
    def periodic_check(self):
        self.failures=0;self.check()
    def check(self,manual=False):
        if self.reply is not None:return
        if not manual and not self.prefs['auto_update']:return
        self.retry.stop()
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
            self.failures=0;self.retry.stop()
            if version_key(release.tag)<=version_key(VERSION):
                if not self.pending_manual:self.pending=None
                if self.manual:self.completed.emit(l('Установлена актуальная версия.','You are up to date.'))
                return
            self.offer(release,self.manual)
            if self.manual:self.completed.emit(l(f'Доступна версия {release.tag}.',f'Version {release.tag} is available.'))
        except (ValueError,TypeError,KeyError) as e:
            if self.manual:self.completed.emit(l('Не удалось проверить обновления: ','Could not check updates: ')+str(e))
            elif self.prefs['auto_update'] and self.failures<len(self.RETRY_DELAYS):
                self.retry.start(self.RETRY_DELAYS[self.failures]);self.failures+=1
        finally:reply.deleteLater()
    def offer(self,release,manual=False):
        if not manual and (not self.prefs['auto_update'] or release.tag==self.prefs['skipped_update'] or release.tag in self.shown):return
        if self.pending_manual and not manual:return
        self.pending=release;self.pending_manual=manual
        self.schedule_show()
    def schedule_show(self,*_):
        if self.pending and not self.presentation.isActive():self.presentation.start()
    def eventFilter(self,obj,event):
        if self.pending and event.type() in (QEvent.WindowActivate,QEvent.Show,QEvent.Hide,QEvent.Close,QEvent.WindowStateChange):
            self.schedule_show()
        return False
    def try_show(self):
        # Wait until a Navigator window is in the foreground. Never interrupt the game or modal dialogs.
        if not self.pending or self.dialog:return
        if not self.pending_manual and (not self.prefs['auto_update'] or self.pending.tag==self.prefs['skipped_update'] or self.pending.tag in self.shown or (self.pending.beta and not self.prefs['include_beta'])):
            self.pending=None;return
        if not self.window.isVisible() or self.window.isMinimized() or getattr(self.window,'_tray_hidden',False) or getattr(self.window,'tutorial_dialog',None):return
        if QApplication.applicationState()!=Qt.ApplicationActive or QApplication.activeModalWidget():return
        active=QApplication.activeWindow()
        if active is None or not active.isVisible() or active.isMinimized():return
        # The map, tree and quest cards are separate top-level windows owned by the main window.
        owner=active
        while owner is not None and owner is not self.window:owner=owner.parentWidget()
        if owner is None:return
        release=self.pending;self.pending=None;self.pending_manual=False;self.shown.add(release.tag)
        self.dialog=UpdateDialog(self.window,release);self.dialog.setAttribute(Qt.WA_DeleteOnClose);self.dialog.finished.connect(self.dialog_closed);self.dialog.open()
    def dialog_closed(self,*_):
        if self.dialog and self.dialog.skip:
            try:self.prefs.save({'skipped_update':self.dialog.release.tag})
            except OSError:pass
        self.dialog=None;self.schedule_show()
