"""One non-modal window per quest. Shared catalog, guides, map data and status store."""
from i18n import tr,english,quest_name,secondary_name,map_name,trader_name
from PySide6.QtCore import Qt,Signal,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import *
from guide_model import render_guide
from quest_model import STATUSES
from prep_display import landmarks
from quest_photos import PhotoDialog,append_section,photo_button_text
from theme import app_icon

def line(text='',style=None):
    w=QLabel(text);w.setWordWrap(True)
    if style:w.setObjectName(style)
    return w

class QuestCardDialog(QDialog):
    show_map=Signal(str,str)
    show_catalog=Signal(str)
    dismissed=Signal(str)

    def __init__(self,key,store,guides,maps,stash_provider,parent=None,mini_cache=None):
        flags=Qt.Dialog|Qt.WindowTitleHint|Qt.WindowCloseButtonHint|Qt.WindowMinimizeButtonHint|Qt.WindowMaximizeButtonHint
        super().__init__(parent,flags)
        self.setModal(False);self.setAttribute(Qt.WA_DeleteOnClose)
        self.key=key;self.store=store;self.guides=guides;self.maps=maps;self.stash_provider=stash_provider
        self.mini_cache=mini_cache;self.mini=None;self.expanded=False;self._dismissed=False
        q=store.by_id[key]
        self.setWindowTitle(quest_name(q)+' · Tarkov Navigator');self.setWindowIcon(app_icon());self.resize(570,680);self.setMinimumSize(420,420)
        root=QVBoxLayout(self);root.setContentsMargins(16,14,16,14);root.setSpacing(9)
        self.title=line(quest_name(q),'heading');root.addWidget(self.title)
        root.addWidget(line(secondary_name(q),'muted'))
        self.info=line();root.addWidget(self.info)
        status=QHBoxLayout();self.status_buttons={}
        for k,v in STATUSES.items():
            b=QPushButton(tr(v));b.clicked.connect(lambda _checked=False,k=k:self.change_status(k));status.addWidget(b);self.status_buttons[k]=b
        root.addLayout(status)
        reqs=[quest_name(store.by_id[x]) for x in q['requirements'] if x in store.by_id]
        if reqs:
            self.req_button=QToolButton();self.req_button.setText(tr('Предшествующие задания (')+str(len(reqs))+')')
            self.req_button.setCheckable(True);self.req_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon);self.req_button.setArrowType(Qt.RightArrow)
            self.reqs=line(', '.join(reqs),'muted');self.reqs.hide()
            self.req_button.toggled.connect(self.toggle_reqs);root.addWidget(self.req_button);root.addWidget(self.reqs)
        self.tabs=QTabWidget();root.addWidget(self.tabs,1)
        self.objectives=QTextBrowser();self.objectives.setOpenLinks(False);self.objectives.setOpenExternalLinks(False);self.objectives.anchorClicked.connect(self.guide_link)
        self.tabs.addTab(self.objectives,tr('Подготовка и прохождение'))
        self.map_page=QWidget();self.map_layout=QVBoxLayout(self.map_page);self.map_layout.setContentsMargins(8,8,8,8)
        self.map_combo=QComboBox()
        for mid,n in q['geo'].items():self.map_combo.addItem(tr(f"{map_name(store.data['maps'].get(mid,mid))} · {n} точек"),mid)
        if not q['geo'] and q.get('curated') and q['maps']:
            for k in q['maps']:self.map_combo.addItem(map_name(store.data['maps'][k])+(' · no exact pins' if english() else ' · без точных меток'),k)
        elif not q['geo']:self.map_combo.addItem(tr('Любая локация' if q.get('any_location') else ('Арена' if q.get('arena') else 'Нет координат в базе')),None)
        self.map_layout.addWidget(self.map_combo)
        self.mini_info=line('','muted');self.map_layout.addWidget(self.mini_info)
        self.map_layout.addStretch()
        self.map_btn=QPushButton(tr('Показать на полной карте'));self.map_btn.setObjectName('primary');self.map_btn.setEnabled(bool(q['geo'] or (q.get('curated') and q['maps'])));self.map_btn.clicked.connect(self.open_map);self.map_layout.addWidget(self.map_btn)
        self.tabs.addTab(self.map_page,tr('Карта'))
        self.tabs.currentChanged.connect(self.tab_changed);self.map_combo.currentIndexChanged.connect(self.update_mini)
        options=QHBoxLayout();root.addLayout(options)
        self.pin=QCheckBox('Always on top' if english() else 'Поверх окон');self.pin.toggled.connect(self.set_pinned);options.addWidget(self.pin)
        self.opacity=QSlider(Qt.Horizontal);self.opacity.setRange(60,100);self.opacity.setValue(100);self.opacity.setMaximumWidth(110);self.opacity.valueChanged.connect(lambda value:self.setWindowOpacity(value/100));options.addWidget(QLabel('Opacity' if english() else 'Прозрачность'));options.addWidget(self.opacity);options.addStretch()
        actions=QHBoxLayout();root.addLayout(actions)
        self.photos_btn=QPushButton(photo_button_text(store,q));self.photos_btn.clicked.connect(self.open_photos);actions.addWidget(self.photos_btn)
        self.wiki_btn=QPushButton(tr('Вики'));self.wiki_btn.setEnabled(bool(q['url']));self.wiki_btn.clicked.connect(self.open_wiki);actions.addWidget(self.wiki_btn)
        self.catalog_btn=QPushButton(tr('В каталоге'));self.catalog_btn.clicked.connect(lambda:self.show_catalog.emit(self.key));actions.addWidget(self.catalog_btn)
        actions.addStretch()
        hide=QPushButton(tr('Скрыть'));hide.setToolTip(tr('Вернуть карточку можно из меню «Карточки» в дереве или повторным кликом по узлу.'));hide.clicked.connect(self.hide);actions.addWidget(hide)
        close=QPushButton(tr('Закрыть'));close.clicked.connect(self.close);actions.addWidget(close)
        self.store.changed.connect(self.status_changed)
        self.refresh_status();self.refresh_guide()

    def set_pinned(self,on):
        visible=self.isVisible();self.setWindowFlag(Qt.WindowStaysOnTopHint,on)
        if visible:self.show()
    def apply_window_preferences(self,prefs):
        self.opacity.setValue(prefs['opacity']);self.pin.setChecked(prefs['pin_cards'])
    def toggle_reqs(self,on):
        self.reqs.setVisible(on);self.req_button.setArrowType(Qt.DownArrow if on else Qt.RightArrow)
    def refresh_status(self):
        q=self.store.by_id[self.key];current=self.store.status(self.key)
        scope=', '.join(map_name(self.store.data['maps'][m]) for m in q['maps']) if q['maps'] else ('See conditions' if english() else 'Смотри условия') if q.get('curated') else tr('Арена' if q.get('arena') else 'Любая локация')
        self.info.setText(tr(f"{q['trader']} · Уровень: {q['level'] or '—'} · {STATUSES[current]}")+' · '+scope)
        for k,b in self.status_buttons.items():
            b.setEnabled(k!=current)
    def change_status(self,status):
        try:self.store.set_status(self.key,status)
        except (OSError,ValueError) as e:QMessageBox.warning(self,tr('Не удалось сохранить статус'),str(e))
    def status_changed(self,key):
        if not key or key==self.key:self.refresh_status()
    def refresh_guide(self):
        q=self.store.by_id[self.key];orientations={}
        for mid in q['geo']:
            m=self.maps.get(mid)
            if not m:continue
            places=landmarks([p for p in m['quests'] if p['task']==self.key])
            if places:orientations[m['name']]=places
        scroll=self.objectives.verticalScrollBar().value()
        self.objectives.setHtml(append_section(render_guide(self.guides.get(self.key),self.guides.verified.get(self.key),self.stash_provider() if self.stash_provider else None,set(self.store.data['maps'].values()),orientations,self.expanded),self.store,q))
        self.objectives.verticalScrollBar().setValue(scroll)
    def open_photos(self):
        q=self.store.by_id[self.key];PhotoDialog(self,self.store,q).exec()
        self.photos_btn.setText(photo_button_text(self.store,q));self.refresh_guide()
    def guide_link(self,url):
        if url.toString()=='navigator:photos':self.open_photos()
        elif url.toString()=='navigator:prep-variants':
            self.expanded=not self.expanded;self.refresh_guide()
        elif url.scheme() in ('https','http'):QDesktopServices.openUrl(url)
    def tab_changed(self,index):
        if self.tabs.widget(index) is self.map_page:
            if self.mini is None:
                from mini_map import QuestMiniMap
                self.mini=QuestMiniMap(maps=self.maps,cache=self.mini_cache)
                self.map_layout.insertWidget(1,self.mini)
            self.update_mini()
    def update_mini(self,*_):
        if self.mini is None:return
        mid=self.map_combo.currentData();points=self.mini.show_quest(mid,self.key)
        places=landmarks(points,4)
        self.mini_info.setText(tr(f'{len(points)} точек')+(' · '+places if places else '') if points else tr('Нет нанесённых точек.'))
    def open_map(self):
        mid=self.map_combo.currentData()
        if mid:self.show_map.emit(mid,self.key)
    def open_wiki(self):
        url=self.store.by_id[self.key]['url']
        if url:QDesktopServices.openUrl(QUrl(url))

    def notify_dismissed(self):
        if not self._dismissed:
            self._dismissed=True;self.dismissed.emit(self.key)
    def done(self,result):
        self.notify_dismissed();super().done(result)
    def closeEvent(self,event):
        self.notify_dismissed();super().closeEvent(event)
