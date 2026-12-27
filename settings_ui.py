"""Small settings and about dialogs. No polling, telemetry or background worker."""
import sys,datetime
from pathlib import Path
from PySide6.QtCore import QUrl,qVersion,Qt
from PySide6.QtGui import QDesktopServices,QKeySequence
from PySide6.QtWidgets import *
from i18n import english
from theme import brand_header,app_icon
from settings_model import VERSION,make_backup,startup_command,SHORTCUT_DEFAULTS,OFFICIAL_REPO
from update_check import parse_repo,version_key,latest_release

def l(ru,en):return en if english() else ru
def muted(s):
    label=QLabel(s);label.setWordWrap(True);label.setObjectName('muted');return label

class SettingsDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent);self.window=parent;self.prefs=parent.prefs;self.startup=parent.startup
        self.setWindowIcon(app_icon());self.setWindowTitle(l('Настройки','Settings'));self.resize(740,610)
        root=QVBoxLayout(self);root.setContentsMargins(18,18,18,18);root.setSpacing(12);root.addWidget(brand_header(l('Настройки','Settings'),'TARKOV NAVIGATOR'))
        tabs=QTabWidget();root.addWidget(tabs,1)
        general=QWidget();g=QVBoxLayout(general);g.setContentsMargins(12,12,12,12);g.setSpacing(9)
        self.autostart=QCheckBox(l('Запускать при входе в Windows','Start when signing in to Windows'));g.addWidget(self.autostart)
        self.startup_error=''
        try:current=self.startup.current()
        except OSError as e:current=None;self.startup_error=str(e)
        self.autostart.setEnabled(self.startup.supported and not self.startup_error);self.autostart.setChecked(bool(current))
        self.startup_initial=bool(current)
        if current and current!=startup_command():g.addWidget(muted(l('Автозапуск указывает на другую папку. Сохранение обновит путь.','Startup points to a different folder. Saving updates the path.')))
        if not self.startup.supported or self.startup_error:g.addWidget(muted(l('Автозапуск доступен только на Windows.','Startup is available only on Windows.') if not self.startup_error else self.startup_error))
        form=QFormLayout();self.language=QComboBox();self.language.addItem('Русский','ru');self.language.addItem('English','en');self.language.setCurrentIndex(self.language.findData(self.prefs['language']));form.addRow(l('Язык интерфейса','Interface language'),self.language)
        self.game_mode=QComboBox();self.game_mode.addItem('PvP','regular');self.game_mode.addItem('PvE','pve');self.game_mode.addItem(l('Сезонный PvP','Seasonal PvP'),'pvp-season');self.game_mode.setCurrentIndex(self.game_mode.findData(self.prefs['game_mode']));form.addRow(l('Режим игры','Game mode'),self.game_mode)
        self.view=QComboBox();self.view.addItem(l('Мои задания','My quests'),'quests');self.view.addItem(l('Карты и рейды','Maps and raids'),'maps');self.view.setCurrentIndex(self.view.findData(self.prefs['start_view']));form.addRow(l('При запуске открыть','Open at startup'),self.view);g.addLayout(form)
        g.addWidget(muted(l('Язык и режим игры применяются после перезапуска. Прогресс режимов хранится отдельно. В английском режиме часть названий предметов и подробных руководств может оставаться на русском.','Language and game mode take effect on restart. Mode progress is stored separately. Some item names and detailed guides may remain in Russian.')))
        self.remember=QCheckBox(l('Запоминать размер и положение главного окна','Remember main window size and position'));self.remember.setChecked(self.prefs['remember_window']);g.addWidget(self.remember)
        self.tutorial_button=QPushButton(l('Посмотреть обучение','View tutorial'));self.tutorial_button.clicked.connect(lambda:parent.open_tutorial(self));g.addWidget(self.tutorial_button)
        g.addStretch();tabs.addTab(general,l('Общие','General'))
        tray=QWidget();t=QVBoxLayout(tray);t.setContentsMargins(12,12,12,12);t.setSpacing(10)
        self.tray=QCheckBox(l('Показывать значок в системном трее','Show notification area icon'));self.tray.setChecked(self.prefs['tray']);t.addWidget(self.tray)
        self.close_tray=QCheckBox(l('При закрытии окна скрывать в трей','Hide to tray on window close'));self.close_tray.setChecked(self.prefs['close_to_tray']);t.addWidget(self.close_tray)
        self.min_tray=QCheckBox(l('При сворачивании скрывать в трей','Hide to tray on minimize'));self.min_tray.setChecked(self.prefs['minimize_to_tray']);t.addWidget(self.min_tray)
        self.start_hidden=QCheckBox(l('Начинать работу скрытым в трее','Start hidden in tray'));self.start_hidden.setChecked(self.prefs['start_hidden']);t.addWidget(self.start_hidden)
        self.tray.toggled.connect(self.toggle_tray);self.toggle_tray(self.tray.isChecked())
        t.addWidget(muted(l('Двойной щелчок по значку открывает приложение. «Выход» в меню трея полностью завершает работу. Если трей недоступен, окно не скрывается.','Double-click the icon to open the app. Exit in the tray menu quits completely. If the tray is unavailable, the window stays visible.')));t.addStretch();tabs.addTab(tray,l('Системный трей','System tray'))
        data=QWidget();d=QVBoxLayout(data);d.setContentsMargins(12,12,12,12);d.setSpacing(9)
        d.addWidget(muted(l('Прогресс хранится на этом ПК. Резервная копия содержит только статусы заданий и отметки посещённых целей.','Progress is stored on this PC. Backups contain only quest statuses and visited goals.')))
        backup=QPushButton(l('Сохранить резервную копию…','Save progress backup…'));backup.clicked.connect(self.backup);d.addWidget(backup)
        folder=QPushButton(l('Открыть папку данных','Open data folder'));folder.clicked.connect(parent.open_data_folder);d.addWidget(folder);d.addWidget(muted(str(parent.profile)));d.addStretch();tabs.addTab(data,l('Данные','Data'))
        appearance=QWidget();a=QFormLayout(appearance);a.setContentsMargins(12,12,12,12)
        self.opacity=QSpinBox();self.opacity.setRange(60,100);self.opacity.setSuffix('%');self.opacity.setValue(self.prefs['opacity']);a.addRow(l('Непрозрачность окон','Window opacity'),self.opacity)
        self.scale=QSpinBox();self.scale.setRange(80,125);self.scale.setSingleStep(5);self.scale.setSuffix('%');self.scale.setValue(self.prefs['scale']);a.addRow(l('Масштаб интерфейса','Interface scale'),self.scale)
        self.pin=QCheckBox(l('Новые карточки поверх всех окон','New cards always on top'));self.pin.setChecked(self.prefs['pin_cards']);a.addRow(self.pin)
        a.addRow(muted(l('Масштаб самой карты регулируется отдельно. Закрепление и прозрачность можно менять в каждой карточке.','Maps have independent zoom. Each card also has its own pin and opacity controls.')));tabs.addTab(appearance,l('Вид','Appearance'))
        keypage=QWidget();kform=QFormLayout(keypage);kform.setContentsMargins(12,12,12,12);self.keys={}
        names={'maps':l('Карты','Maps'),'tree':l('Дерево квестов','Quest tree'),'import':l('Импорт заданий','Import quests'),'search':l('Поиск в каталоге','Catalog search'),'card':l('Карточка выбранного задания','Selected quest card')}
        for k,title in names.items():
            editor=QKeySequenceEdit(QKeySequence(self.prefs['key_'+k]));editor.setMaximumSequenceLength(1);editor.setClearButtonEnabled(True);self.keys[k]=editor;kform.addRow(title,editor)
        reset=QPushButton(l('Сбросить клавиши','Reset shortcuts'));reset.clicked.connect(lambda:[e.setKeySequence(QKeySequence(SHORTCUT_DEFAULTS[k])) for k,e in self.keys.items()]);kform.addRow(reset)
        kform.addRow(muted(l('Работают только в окнах Navigator. Не перехватывают клавиши в игре. Пустое поле отключает сочетание.','Shortcuts work only in Navigator windows, never intercept keys in the game. Clear to disable.')));tabs.addTab(keypage,l('Клавиши','Shortcuts'))
        update=QWidget();u=QVBoxLayout(update);u.setContentsMargins(12,12,12,12);u.addWidget(muted(l('Проверка на GitHub при запуске и раз в 6 часов. Встроенное обновление по твоему решению.','Checks GitHub on startup and every 6 hours. In-app updates only with your approval.')))
        self.auto_update=QCheckBox(l('Автоматически проверять обновления','Check automatically'));self.auto_update.setChecked(self.prefs['auto_update']);u.addWidget(self.auto_update)
        self.beta=QCheckBox(l('Показывать бета-версии','Include beta releases'));self.beta.setChecked(self.prefs['include_beta']);u.addWidget(self.beta)
        self.repo=QLineEdit(self.prefs['release_repo'] or OFFICIAL_REPO);self.repo.setText(OFFICIAL_REPO);self.repo.setReadOnly(True);u.addWidget(self.repo)
        self.check_button=QPushButton(l('Проверить обновления','Check for updates'));self.check_button.clicked.connect(self.check_update);u.addWidget(self.check_button);self.update_result=muted('');u.addWidget(self.update_result)
        self.release_link=QPushButton(l('Открыть страницу релизов','Open release page'));self.release_link.setEnabled(False);self.release_link.clicked.connect(self.open_release);u.addWidget(self.release_link);u.addStretch();tabs.addTab(update,l('Обновления','Updates'))
        self.reply=None;self.release_url=''
        bottom=QHBoxLayout();bottom.addStretch()
        cancel=QPushButton(l('Отмена','Cancel'));cancel.clicked.connect(self.reject);bottom.addWidget(cancel)
        save=QPushButton(l('Сохранить','Save'));save.setObjectName('primary');save.clicked.connect(self.save);bottom.addWidget(save);root.addLayout(bottom)
    def open_release(self):
        if self.release_url:QDesktopServices.openUrl(QUrl(self.release_url))
    def check_update(self):
        from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest
        try:repo=parse_repo(self.repo.text())
        except ValueError:
            self.update_result.setText(l('Укажи адрес в формате owner/repository.','Enter owner/repository.'));return
        self.manager=QNetworkAccessManager(self)
        req=QNetworkRequest(QUrl('https://api.github.com/repos/'+repo+'/releases?per_page=30'))
        req.setRawHeader(b'Accept',b'application/vnd.github+json');req.setRawHeader(b'User-Agent',b'TarkovNavigator')
        req.setTransferTimeout(10000);req.setAttribute(QNetworkRequest.RedirectPolicyAttribute,QNetworkRequest.ManualRedirectPolicy)
        self.release_url='https://github.com/'+repo+'/releases';self.release_link.setEnabled(True);self.check_button.setEnabled(False)
        self.update_result.setText(l('Проверяем…','Checking…'));self.reply=self.manager.get(req);self.reply.finished.connect(self.update_finished)
    def update_finished(self):
        import json
        reply=self.reply
        if reply is None:return
        try:
            from PySide6.QtNetwork import QNetworkReply
            if reply.error()!=QNetworkReply.NoError:raise ValueError(reply.errorString())
            release=latest_release(json.loads(bytes(reply.readAll())),OFFICIAL_REPO,self.beta.isChecked());tag=release.tag;newer=version_key(tag)>version_key(VERSION)
            if newer:
                self.release_url=release.url
                if self.window.updates:
                    self.window.updates.offer(release,manual=True)
            self.update_result.setText(l(f'Доступна версия {tag}.',f'Version {tag} is available.') if newer else l(f'Новых версий нет ({tag}).',f'No newer version ({tag}).'))
        except (ValueError,KeyError,TypeError) as e:self.update_result.setText(l('Не удалось проверить: ','Could not check: ')+str(e))
        finally:reply.deleteLater();self.reply=None;self.check_button.setEnabled(True)
    def toggle_tray(self,on):
        for w in (self.close_tray,self.min_tray,self.start_hidden):w.setEnabled(on)
    def backup(self):
        path,_=QFileDialog.getSaveFileName(self,l('Резервная копия','Progress backup'),f'TarkovNavigator-progress-{datetime.date.today().isoformat()}.zip','ZIP (*.zip)')
        if not path:return
        if not path.lower().endswith('.zip'):path+='.zip'
        try:n=make_backup(path,self.window.profile)
        except OSError as e:QMessageBox.warning(self,l('Ошибка','Error'),str(e));return
        QMessageBox.information(self,l('Резервная копия','Progress backup'),l(f'Сохранено файлов: {n}.' if n else 'Прогресс ещё не создан.',f'Files saved: {n}.' if n else 'No progress files yet.'))
    def save(self):
        new={'language':self.language.currentData(),'game_mode':self.game_mode.currentData(),'start_view':self.view.currentData(),'remember_window':self.remember.isChecked(),'tray':self.tray.isChecked(),'close_to_tray':self.close_tray.isChecked(),'minimize_to_tray':self.min_tray.isChecked(),'start_hidden':self.start_hidden.isChecked()}
        try:
            new.update({'opacity':self.opacity.value(),'scale':self.scale.value(),'pin_cards':self.pin.isChecked(),'release_repo':OFFICIAL_REPO,'auto_update':self.auto_update.isChecked(),'include_beta':self.beta.isChecked()})
            shortcuts=[e.keySequence().toString(QKeySequence.PortableText) for e in self.keys.values()]
            used=[k for k in shortcuts if k]
            if len(used)!=len(set(used)):raise ValueError(l('Сочетания клавиш не должны повторяться.','Shortcuts must be unique.'))
            new.update({'key_'+k:v for k,v in zip(self.keys,shortcuts)})
            if self.autostart.isEnabled():
                current=self.startup.current();wanted=self.autostart.isChecked()
                if wanted and current!=startup_command():self.startup.set(True)
                elif not wanted and current:self.startup.set(False)
            self.prefs.save(new)
        except (OSError,ValueError) as e:
            QMessageBox.warning(self,l('Не удалось сохранить','Could not save'),str(e));return
        self.window.apply_preferences()
        from i18n import LANG
        if new['language']!=LANG or new['game_mode']!=self.window.main_quest_store.mode:QMessageBox.information(self,l('Перезапуск приложения','Restart required'),l('Перезапусти приложение через «Выход», чтобы применить язык и режим игры.','Exit and restart the app to apply language and game mode.'))
        self.accept()

class AboutDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent);self.setWindowTitle(l('О приложении','About'));self.setWindowIcon(app_icon());self.resize(650,520)
        root=QVBoxLayout(self);root.setContentsMargins(18,18,18,18);root.setSpacing(9)
        root.addWidget(brand_header('Tarkov Navigator',f'VERSION {VERSION} · BETA'))
        root.addWidget(muted(l('Неофициальный локальный помощник игрока Escape from Tarkov.','Unofficial local companion for Escape from Tarkov.')))
        text=QTextBrowser();text.setOpenExternalLinks(True);root.addWidget(text,1)
        text.setHtml(l(
            '<h3>Возможности</h3><p>Карты, квесты, дерево зависимостей, подготовка и план маршрута. Ручной прогресс.</p><h3>Конфиденциальность</h3><p>Нет доступа к процессу игры и телеметрии. Проверка обновлений обращается только к GitHub, если включена. Маршрут приблизительный.</p><h3>Источники и лицензии</h3>',
            '<h3>Features</h3><p>Maps, quests, dependency tree, preparation and route planning. Manual progress.</p><h3>Privacy</h3><p>No game process access or telemetry. Update checks contact GitHub only when enabled. Routes are approximate.</p><h3>Sources and licenses</h3>')+
            '<p><a href="https://tarkov.dev/">Tarkov.dev</a> · <a href="https://github.com/the-hideout/tarkov-dev-svg-maps">Shebuka / Tarkov.dev SVG Maps</a> · <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a><br><a href="https://doc.qt.io/qtforpython-6/">PySide6 / Qt</a> (LGPL/GPL)</p>'+
            l('<p>Не связан с Battlestate Games. Базы PvP, PvE и сезонного PvP — снимки, не актуализация в реальном времени. Собственный код — MIT; карты и данные имеют отдельные лицензии.</p>','<p>Not affiliated with Battlestate Games. PvP, PvE and seasonal PvP database snapshots, not live updates. Original code is MIT; maps and data have separate licenses.</p>')+
            l('<h3>Юридическая информация</h3>','<h3>Legal information</h3>')+
            '<p><a href="https://github.com/Artem877/TarkovNavigator/blob/main/LEGAL.md">Legal / Юридическое уведомление</a> · <a href="https://github.com/Artem877/TarkovNavigator/blob/main/RIGHTS.md">Rights holders / Правообладателям</a> · <a href="https://github.com/Artem877/TarkovNavigator/blob/main/LICENSES.md">Licenses / Лицензии</a></p>'+
            f'<p>Python {sys.version.split()[0]} · Qt {qVersion()} (LGPLv3)</p>')
        bottom=QHBoxLayout();bottom.addStretch();b=QPushButton(l('Закрыть','Close'));b.clicked.connect(self.accept);bottom.addWidget(b);root.addLayout(bottom)
