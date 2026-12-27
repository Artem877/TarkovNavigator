"""Tarkov Navigator: independent maps and quests desktop app."""
from i18n import tr,english,quest_name,secondary_name,map_name,trader_name
import sys
from pathlib import Path
from PySide6.QtCore import Qt,QStandardPaths,QEvent,QTimer,QLockFile,QByteArray,QUrl
from PySide6.QtGui import QDesktopServices,QShortcut,QKeySequence
from PySide6.QtWidgets import *
from theme import STYLE,app_icon,palette,scaled_style
from quest_model import QuestStore
from settings_model import Preferences,WindowsStartup,VERSION
from settings_ui import SettingsDialog,AboutDialog

class Window(QMainWindow):
    def __init__(self,quest_store=None,prefs=None,startup=None):
        super().__init__();self.setWindowTitle('Tarkov Navigator · '+VERSION);self.resize(1450,900);self.setMinimumSize(900,600);self.setWindowIcon(app_icon())
        self.profile=quest_store.path.parent if quest_store is not None else Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation));self.prefs=prefs or Preferences(self.profile/'settings.json')
        self.quest_store=quest_store if quest_store is not None else QuestStore(mode=self.prefs["game_mode"]);self.startup=startup or WindowsStartup();self.tray=None;self.force_exit=False;self._tray_hidden=False;self._hidden_windows=[];self._pending_start_view=False
        self.snapshot=None;self.snapshot_path=None;self.raid_window=None;self.tree_window=None;self.shortcuts=[]
        from quest_ui import QuestPage
        self.quest_page=QuestPage(self.quest_store,self,lambda:self.snapshot)
        self.main_tabs=QTabWidget();self.main_tabs.addTab(self.quest_page,'Quests' if english() else 'Мои задания')
        self.main_tabs.tabBar().hide();self.season_page=None;self.setCentralWidget(self.main_tabs)
        self.season_timer=QTimer(self);self.season_timer.timeout.connect(self.update_season_tab);self.season_timer.start(60000)
        self.update_season_tab()
        self.quest_page.show_map.connect(self.open_quest_map)
        self.quest_page.show_maps.connect(self.open_maps)
        self.quest_page.show_tree.connect(self.open_tree)
        self.quest_page.import_active.connect(self.open_import)
        menu=self.menuBar().addMenu(tr('Данные схрона'))
        menu.addAction(tr('Подключить сохранённый JSON (необязательно)'),self.choose_snapshot)
        self.reload_action=menu.addAction(tr('Обновить из файла'),self.reload_snapshot);self.reload_action.setEnabled(False)
        self.disconnect_action=menu.addAction(tr('Отключить'),self.disconnect_snapshot);self.disconnect_action.setEnabled(False)
        self.statusBar().showMessage(tr('Карты и задания работают независимо. Проверка вещей — через необязательный файл схрона.'))
        settings=self.menuBar().addMenu(tr('Настройки'))
        settings.addAction(tr('Настройки'),self.open_settings)
        self.tutorial_action=settings.addAction('Tutorial' if english() else 'Обучение',lambda:self.open_tutorial())
        settings.addAction(tr('О приложении'),self.open_about)
        settings.addSeparator()
        settings.addAction('Exit' if english() else 'Выход',self.exit_app)
        if self.prefs['remember_window'] and self.prefs['geometry']:
            try:self.restoreGeometry(QByteArray.fromBase64(self.prefs['geometry'].encode('ascii')))
            except (ValueError,TypeError):pass
        self.apply_preferences()
        self.updates=None;self.tutorial_dialog=None;self._tutorial_startup=False;self._tutorial_shown_session=False

    def update_season_tab(self):
        from season_content import active
        if active():
            if self.season_page is None:
                from season_ui import SeasonPage
                self.season_page=SeasonPage(self);self.main_tabs.addTab(self.season_page,'UNTAR Control');self.main_tabs.tabBar().show()
            else:self.season_page.tick()
        elif self.season_page is not None:
            self.main_tabs.setCurrentWidget(self.quest_page);self.main_tabs.removeTab(self.main_tabs.indexOf(self.season_page))
            self.season_page.deleteLater();self.season_page=None;self.main_tabs.tabBar().hide()
        if self.raid_window is not None:self.raid_window.update_season_controls()
    def choose_snapshot(self):
        path,_=QFileDialog.getOpenFileName(self,tr('Сохранённый проект Stash Lab'),'',tr('Проект JSON (*.json)'))
        if path:self.load_snapshot(path)
    def load_snapshot(self,path):
        from stash_snapshot import StashSnapshot
        try:new=StashSnapshot.load(path)
        except (OSError,ValueError,TypeError) as e:
            QMessageBox.warning(self,tr('Не удалось прочитать схрон'),str(e));return False
        self.snapshot=new;self.snapshot_path=str(path);self.reload_action.setEnabled(True);self.disconnect_action.setEnabled(True)
        self.quest_page.update_detail();self.refresh_preparation();self.statusBar().showMessage(tr(f'Снимок схрона: {Path(path).name} · {len(new.items)} предметов · только чтение'))
        return True
    def refresh_preparation(self):
        if self.raid_window is not None:self.raid_window.refresh_preparation()
        if self.tree_window is not None:self.tree_window.refresh_cards()
    def reload_snapshot(self):
        if self.snapshot_path:self.load_snapshot(self.snapshot_path)
    def disconnect_snapshot(self):
        self.snapshot=None;self.snapshot_path=None;self.reload_action.setEnabled(False);self.disconnect_action.setEnabled(False);self.quest_page.update_detail();self.refresh_preparation()
        self.statusBar().showMessage(tr('Снимок схрона отключён. Карты и задания доступны.'))
    def open_import(self):
        from quest_import_ui import ImportDialog
        self.restore_from_tray();self.main_tabs.setCurrentWidget(self.quest_page);dialog=ImportDialog(self,self.quest_store)
        if dialog.exec()==QDialog.Accepted:
            self.quest_page.reset_filters();self.quest_page.status.setCurrentIndex(self.quest_page.status.findData('active'))
            self.statusBar().showMessage((f'Added active: {dialog.added}; completed prerequisites: {dialog.completed}' if english() else f'Активных добавлено: {dialog.added}; завершено по цепочкам: {dialog.completed}'),8000)
    def focus_search(self):
        self.restore_from_tray();self.main_tabs.setCurrentWidget(self.quest_page);self.quest_page.search.setFocus();self.quest_page.search.selectAll()
    def open_selected_card(self):
        key=self.quest_page.current_id
        if key:self.open_tree(key);self.tree_window.open_popup(key)
    def open_tree(self,key=''):
        from quest_tree_ui import QuestTreeDialog
        if self.tree_window is None:
            self.tree_window=QuestTreeDialog(self.quest_store,self,self.quest_page.guides,self.quest_page.mini.maps,lambda:self.snapshot,self.quest_page.mini.cache);self.tree_window.open_card.connect(self.open_card);self.tree_window.show_map.connect(self.open_quest_map)
        key=key or self.quest_page.current_id or next(iter(self.quest_store.by_id))
        self.tree_window.setWindowOpacity(self.prefs['opacity']/100);self.tree_window.set_focus(key);self.tree_window.show();self.tree_window.raise_()
    def open_card(self,key):
        self.main_tabs.setCurrentWidget(self.quest_page);self.quest_page.select_quest(key);self.show();self.raise_();self.activateWindow()
    def open_quest_map(self,map_id,quest_id):
        self.open_maps();self.raid_window.focus_quest(map_id,quest_id)
        from season_content import active
        if active() and self.quest_store.by_id.get(quest_id,{}).get('curated'):self.raid_window.season_layer.setChecked(True)
    def open_maps(self):
        from map_ui import RaidWindow
        if self.raid_window is None:self.raid_window=RaidWindow(self,self.quest_store,lambda:self.snapshot)
        self.raid_window.setWindowOpacity(self.prefs['opacity']/100);self.raid_window.show();self.raid_window.raise_();self.raid_window.activateWindow()
    def open_settings(self):
        self.restore_from_tray()
        SettingsDialog(self).exec()
        if self.updates:self.updates.start();self.updates.try_show()
    def showEvent(self,event):
        super().showEvent(event)
        if getattr(self,'_tutorial_startup',False):
            QTimer.singleShot(0,self.maybe_show_tutorial)
    def maybe_show_tutorial(self):
        if self.isVisible() and not self._tray_hidden and not self.prefs['tutorial_seen'] and not self._tutorial_shown_session:
            self.open_tutorial()
    def open_tutorial(self,parent=None):
        if self.tutorial_dialog is not None:
            self.tutorial_dialog.raise_();self.tutorial_dialog.activateWindow();return self.tutorial_dialog
        from tutorial_ui import TutorialDialog
        self._tutorial_shown_session=True
        dialog=TutorialDialog(parent or self);self.tutorial_dialog=dialog
        dialog.finished.connect(self.finish_tutorial);dialog.show();dialog.raise_();dialog.activateWindow()
        return dialog
    def finish_tutorial(self,_result):
        dialog=self.tutorial_dialog;self.tutorial_dialog=None
        # Both Skip/close and Finish suppress the first-run prompt. Replay stays available.
        try:
            if not self.prefs['tutorial_seen']:self.prefs.save({'tutorial_seen':True})
        except OSError:
            self.statusBar().showMessage('Could not save tutorial preference.' if english() else 'Не удалось сохранить отметку обучения.',7000)
        if dialog is not None:dialog.deleteLater()
        if self.updates:QTimer.singleShot(0,self.updates.try_show)
    def open_about(self):
        AboutDialog(self).exec()
    def open_data_folder(self):
        try:self.profile.mkdir(parents=True,exist_ok=True);QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.profile)))
        except OSError as e:QMessageBox.warning(self,'Error' if english() else 'Ошибка',str(e))
    def tray_available(self):
        return bool(self.tray and self.tray.isVisible() and QSystemTrayIcon.isSystemTrayAvailable())
    def apply_preferences(self):
        self.setWindowOpacity(self.prefs['opacity']/100)
        QApplication.instance().setStyleSheet(scaled_style(self.prefs['scale']))
        self.quest_page.table.verticalHeader().setDefaultSectionSize(round(34*self.prefs['scale']/100))
        for w in self.child_windows():
            if hasattr(w,'apply_window_preferences'):w.apply_window_preferences(self.prefs)
            else:w.setWindowOpacity(self.prefs['opacity']/100)
        for shortcut in self.shortcuts:shortcut.setEnabled(False);shortcut.deleteLater()
        self.shortcuts=[]
        actions={'maps':self.open_maps,'tree':lambda:self.open_tree(),'import':self.open_import,'search':self.focus_search,'card':self.open_selected_card}
        for name,callback in actions.items():
            seq=QKeySequence(self.prefs['key_'+name],QKeySequence.PortableText)
            if seq.isEmpty():continue
            shortcut=QShortcut(seq,self);shortcut.setContext(Qt.ApplicationShortcut);shortcut.activated.connect(callback);self.shortcuts.append(shortcut)
        if self.prefs['tray'] and QSystemTrayIcon.isSystemTrayAvailable():
            if self.tray is None:
                self.tray=QSystemTrayIcon(app_icon(),self);self.tray.setToolTip('Tarkov Navigator')
                self.tray_menu=QMenu(self)
                self.tray_menu.addAction('Open' if english() else 'Открыть',self.restore_from_tray)
                self.tray_menu.addAction(tr('Карты и рейды'),self.tray_maps)
                self.tray_menu.addAction(tr('Настройки'),self.open_settings)
                self.tray_menu.addSeparator();self.tray_menu.addAction('Exit' if english() else 'Выход',self.exit_app)
                self.tray.setContextMenu(self.tray_menu);self.tray.activated.connect(self.tray_activated)
            self.tray.show()
        elif self.tray is not None:
            if self._tray_hidden:self.restore_from_tray()
            self.tray.hide()
    def tray_activated(self,reason):
        if reason in (QSystemTrayIcon.Trigger,QSystemTrayIcon.DoubleClick):self.restore_from_tray()
    def tray_maps(self):
        self.restore_from_tray();self.open_maps()
    def child_windows(self):
        parts=[]
        if self.raid_window is not None:
            parts.append(self.raid_window)
            if self.raid_window.prep_dialog is not None:parts.append(self.raid_window.prep_dialog)
        if self.tree_window is not None:parts.extend([self.tree_window,*self.tree_window.cards.values()])
        return parts
    def hide_to_tray(self):
        if not self.tray_available() or self._tray_hidden:return False
        self._hidden_windows=[w for w in self.child_windows() if w.isVisible()]
        for w in reversed(self._hidden_windows):w.hide()
        self._tray_hidden=True;self.hide();return True
    def restore_from_tray(self):
        if self.isMinimized():self.showNormal()
        else:self.show()
        if self._tray_hidden:
            self._tray_hidden=False;parts=self._hidden_windows;self._hidden_windows=[]
            from shiboken6 import isValid
            for w in parts:
                if isValid(w):w.show()
        self.raise_();self.activateWindow()
        if self._pending_start_view:
            self._pending_start_view=False;self.open_maps()
        if self._tutorial_startup:QTimer.singleShot(0,self.maybe_show_tutorial)
    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange and hasattr(self,'prefs') and self.isMinimized() and self.prefs['minimize_to_tray']:
            QTimer.singleShot(0,self.handle_minimized)
    def handle_minimized(self):
        if self.isMinimized():self.hide_to_tray()
    def save_window(self):
        try:self.prefs.save({'geometry':bytes(self.saveGeometry().toBase64()).decode('ascii') if self.prefs['remember_window'] else ''})
        except OSError:pass
    def exit_app(self):
        self.force_exit=True;self.close();QApplication.instance().quit()
    def closeEvent(self,e):
        if not self.force_exit and self.prefs['close_to_tray'] and self.hide_to_tray():
            e.ignore();return
        self.save_window()
        if self.raid_window is not None:self.raid_window.close()
        if self.tree_window is not None:self.tree_window.close()
        if self.tray is not None:self.tray.hide()
        e.accept()

def main():
    if sys.platform=='win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Navigator.Desktop.Standalone')
    app=QApplication(sys.argv)
    app.setApplicationName('TarkovStashOptimizer');app.setApplicationDisplayName('Tarkov Navigator')
    profile=Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation));profile.mkdir(parents=True,exist_ok=True)
    prefs=Preferences(profile/'settings.json')
    from i18n import set_language
    set_language(prefs['language'])
    lock=QLockFile(str(profile/'navigator.lock'));lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        if '--autostart' not in sys.argv:QMessageBox.information(None,'Tarkov Navigator','The app is already running. Check the tray.' if english() else 'Приложение уже запущено. Проверь системный трей.')
        return
    qt_translator=None
    if not english():
        from PySide6.QtCore import QTranslator,QLibraryInfo
        qt_translator=QTranslator(app)
        if qt_translator.load('qtbase_ru',QLibraryInfo.path(QLibraryInfo.TranslationsPath)):app.installTranslator(qt_translator)
    app.setStyle('Fusion');app.setPalette(palette());app.setWindowIcon(app_icon());app.setStyleSheet(STYLE)
    window=Window(prefs=prefs)
    window._tutorial_startup=True
    if prefs['start_hidden'] and window.hide_to_tray():window._pending_start_view=prefs['start_view']=='maps'
    else:
        window.show()
        if prefs['start_view']=='maps':window.open_maps()
    from update_ui import UpdateService
    window.updates=UpdateService(window);window.updates.start()
    app.aboutToQuit.connect(window.save_window)
    try:sys.exit(app.exec())
    finally:lock.unlock()
if __name__=='__main__':
    if '--self-test' in sys.argv:
        from frozen_smoke import run
        sys.exit(run())
    main()
