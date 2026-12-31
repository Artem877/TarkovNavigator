from i18n import tr,english,quest_name,secondary_name,map_name,trader_name
from PySide6.QtCore import Qt,QAbstractTableModel,QModelIndex,QSortFilterProxyModel,QUrl,Signal
from PySide6.QtGui import QColor,QDesktopServices
from PySide6.QtWidgets import *
from quest_model import STATUSES,norm,matches
from quest_photos import PhotoDialog,PhotoBrowser,section_html
from guide_model import GuideStore,render_guide
from catalog_data import MODES,maps_for
from mini_map import QuestMiniMap
from theme import brand_header
from prep_display import landmarks

class QuestTable(QAbstractTableModel):
    HEADERS=[tr('Задание'),tr('Торговец'),tr('Уровень'),tr('Точки'),tr('Статус')]
    def __init__(self,store,parent=None,*,known_levels_first=False):
        super().__init__(parent);self.store=store;self.known_levels_first=known_levels_first;self.quests=store.data['quests'];self.row_ids={q['id']:i for i,q in enumerate(self.quests)}
        self.search_keys=[norm(q['ru']+' '+q['en']) for q in self.quests];store.changed.connect(self.status_changed)
    def rowCount(self,parent=QModelIndex()):return 0 if parent.isValid() else len(self.quests)
    def columnCount(self,parent=QModelIndex()):return 0 if parent.isValid() else len(self.HEADERS)
    def headerData(self,i,orientation,role=Qt.DisplayRole):
        if orientation==Qt.Horizontal and role==Qt.DisplayRole:return tr(self.HEADERS[i])
    def data(self,index,role=Qt.DisplayRole):
        if not index.isValid():return None
        q=self.quests[index.row()];c=index.column();status=self.store.status(q['id'])
        if role==Qt.DisplayRole:return (quest_name(q),trader_name(q['trader']),q['level'] or '—',sum(q['geo'].values()),tr(STATUSES[status]))[c]
        if role==Qt.UserRole:return (quest_name(q).casefold(),trader_name(q['trader']).casefold(),q['level'] or (10**6 if self.known_levels_first else 0),sum(q['geo'].values()),status)[c]
        if role==Qt.ToolTipRole:return q['ru']+' / '+q['en']
        if role==Qt.ForegroundRole and c==4:return QColor({'active':'#9ed6ae','done':'#9ab9dc','new':'#b0bdb4'}[status])
        if role==Qt.TextAlignmentRole and c in (2,3):return Qt.AlignCenter
    def status_changed(self,key):
        if not key and self.quests:
            self.dataChanged.emit(self.index(0,4),self.index(len(self.quests)-1,4),[Qt.DisplayRole,Qt.UserRole,Qt.ForegroundRole]);return
        row=self.row_ids.get(key)
        if row is not None:self.dataChanged.emit(self.index(row,4),self.index(row,4),[Qt.DisplayRole,Qt.UserRole,Qt.ForegroundRole])

class QuestFilter(QSortFilterProxyModel):
    def __init__(self,store,parent=None):
        super().__init__(parent);self.store=store;self.query='';self.status='all';self.trader='all';self.map='all';self.setSortRole(Qt.UserRole);self.setDynamicSortFilter(True)
    def filterAcceptsRow(self,row,parent):
        model=self.sourceModel();q=model.quests[row]
        return (all(t in model.search_keys[row] for t in self.query.split()) and
            (self.status=='all' or self.store.status(q['id'])==self.status) and
            (self.trader=='all' or q['trader']==self.trader) and
            (self.map=='all' or (self.map=='none' and not q['geo']) or (self.map=='any' and q.get('any_location')) or self.map in q['maps']))
    def refresh_filter(self):self.invalidateFilter()

def label(text,name=None):
    l=QLabel(text);l.setWordWrap(True)
    if name:l.setObjectName(name)
    return l
def button(text,callback,primary=False):
    b=QPushButton(text);b.clicked.connect(callback)
    if primary:b.setObjectName('primary')
    return b

class QuestPage(QWidget):
    show_map=Signal(str,str)
    show_maps=Signal()
    show_tree=Signal(str)
    import_active=Signal()
    def __init__(self,store,parent=None,stash_provider=None,*,title=None,subtitle=None,known_levels_first=False):
        super().__init__(parent);self.store=store;self.current_id=None;self.expanded_variants=False;self.stash_provider=stash_provider;self.known_levels_first=known_levels_first;self.guides=GuideStore(store.mode)
        outer=QVBoxLayout(self);outer.setContentsMargins(16,12,16,12);outer.setSpacing(12)
        top=QHBoxLayout();top.addWidget(brand_header(title or tr('Мои задания'),subtitle or 'TARKOV NAVIGATOR · '+MODES[store.mode]),1)
        top.addWidget(button('Import quests' if english() else 'Импорт заданий',self.import_active.emit));top.addWidget(button(tr('Дерево квестов'),lambda:self.show_tree.emit(self.current_id or '')));top.addWidget(button(tr('Карты и рейды'),lambda:self.show_maps.emit(),True));outer.addLayout(top)
        self.counters=label('','metric');outer.addWidget(self.counters)
        controls=QHBoxLayout();self.search=QLineEdit();self.search.setPlaceholderText(tr('Поиск задания (RU / EN)'));controls.addWidget(self.search,3)
        self.status=QComboBox()
        for k,v in [('all',tr('Все статусы')),*STATUSES.items()]:self.status.addItem(tr(v),k)
        self.trader=QComboBox();self.trader.addItem(tr('Все торговцы'),'all')
        for t in sorted({q['trader'] for q in store.by_id.values()}):self.trader.addItem(trader_name(t),t)
        self.location=QComboBox();self.location.addItem(tr('Все локации'),'all');self.location.addItem(tr('Без точек на карте'),'none');self.location.addItem(tr('Любая локация'),'any')
        for k,v in sorted(store.data['maps'].items(),key=lambda x:x[1]):self.location.addItem(map_name(v),k)
        for w in (self.status,self.trader,self.location):controls.addWidget(w,1)
        controls.addWidget(button(tr('Сбросить'),self.reset_filters));outer.addLayout(controls)
        self.model=QuestTable(store,self,known_levels_first=known_levels_first);self.proxy=QuestFilter(store,self);self.proxy.setSourceModel(self.model)
        split=QSplitter();outer.addWidget(split,1)
        self.table=QTableView();self.table.setModel(self.proxy);self.table.setWordWrap(False);self.table.setSelectionBehavior(QAbstractItemView.SelectRows);self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setShowGrid(False);self.table.setSortingEnabled(True);self.table.sortByColumn(0,Qt.AscendingOrder);self.table.setAlternatingRowColors(True);self.table.verticalHeader().hide();self.table.verticalHeader().setDefaultSectionSize(34)
        h=self.table.horizontalHeader();h.setSectionResizeMode(0,QHeaderView.Stretch)
        for i,width in [(1,115),(2,82),(3,62),(4,95)]:
            h.setSectionResizeMode(i,QHeaderView.Interactive);self.table.setColumnWidth(i,width)
        split.addWidget(self.table)
        detail=QFrame();detail.setObjectName('panel');right=QVBoxLayout(detail);right.setContentsMargins(16,16,16,16);right.setSpacing(9)
        self.name=label(tr('Выбери задание'),'heading');right.addWidget(self.name)
        self.english=label('','muted');right.addWidget(self.english)
        self.info=label('');right.addWidget(self.info)
        right.addWidget(label(tr('Статус задания'),'section'))
        actions=QHBoxLayout();self.state_buttons={}
        for k,v in STATUSES.items():
            b=button(tr(v),lambda _checked=False,k=k:self.set_current_status(k),k=='active');actions.addWidget(b);self.state_buttons[k]=b
        right.addLayout(actions)
        self.reqs=label('','muted');right.addWidget(self.reqs)
        right.addWidget(label(tr('Точки задания'),'section'))
        self.map_combo=QComboBox();right.addWidget(self.map_combo)
        self.mini=QuestMiniMap(maps={m["id"]:m for m in maps_for(store.mode)["maps"]});right.addWidget(self.mini)
        self.mini_info=label('','muted');right.addWidget(self.mini_info)
        self.map_btn=button(tr('Показать на полной карте'),self.open_map,True);right.addWidget(self.map_btn)
        self.coverage=label('','muted');right.addWidget(self.coverage)
        self.objectives=PhotoBrowser();self.objectives.setOpenExternalLinks(False);self.objectives.setOpenLinks(False);self.objectives.anchorClicked.connect(self.guide_link);self.objectives.gallery_changed.connect(self.refresh_gallery);self.objectives.setMinimumHeight(160);right.addWidget(self.objectives,1)
        if known_levels_first:
            # In the UNTAR profile, show instructions before the optional map preview.
            right.removeWidget(self.coverage);right.removeWidget(self.objectives)
            pos=right.indexOf(self.reqs)+1
            right.insertWidget(pos,self.coverage);right.insertWidget(pos+1,self.objectives,1);self.objectives.setMinimumHeight(190)
        self.wiki_btn=button(tr('Подробное описание на вики'),self.open_wiki);right.addWidget(self.wiki_btn)
        self.footer=label(tr('Статусы сохраняются локально. Отметка задачи не подтверждает её выполнение в игре.'),'muted');right.addWidget(self.footer)
        detail_scroll=QScrollArea();detail_scroll.setWidgetResizable(True);detail_scroll.setWidget(detail);detail_scroll.setMinimumWidth(310);split.addWidget(detail_scroll);split.setSizes([710,550])
        self.map_combo.currentIndexChanged.connect(self.update_mini)
        self.search.textChanged.connect(self.filter_changed)
        for w in (self.status,self.trader,self.location):w.currentIndexChanged.connect(self.filter_changed)
        self.table.selectionModel().currentRowChanged.connect(self.row_changed)
        self.store.changed.connect(self.on_status_changed)
        if store.load_warning:self.footer.setText(tr('Ошибка чтения файла прогресса: ')+store.load_warning)
        self.filter_changed();self.update_detail()
    def select_quest(self,key):
        if key not in self.model.row_ids:return
        self.reset_filters();source=self.model.index(self.model.row_ids[key],0);idx=self.proxy.mapFromSource(source)
        if idx.isValid():self.table.selectRow(idx.row());self.table.scrollTo(idx);self.current_id=key;self.update_detail()
    def reset_filters(self):
        for w in (self.status,self.trader,self.location):w.blockSignals(True);w.setCurrentIndex(0);w.blockSignals(False)
        self.search.clear();self.filter_changed()
    def filter_changed(self,*_):
        self.proxy.query=norm(self.search.text());self.proxy.status=self.status.currentData();self.proxy.trader=self.trader.currentData();self.proxy.map=self.location.currentData();self.proxy.refresh_filter()
        self.update_counters()
        if self.proxy.rowCount() and not self.table.currentIndex().isValid():self.table.selectRow(0)
        elif not self.proxy.rowCount():self.current_id=None;self.update_detail()
    def row_changed(self,current,previous):
        source=self.proxy.mapToSource(current)
        self.expanded_variants=False;self.current_id=self.model.quests[source.row()]['id'] if source.isValid() else None;self.update_detail()
    def update_counters(self):
        n=len(self.store.by_id);a=len(self.store.active_ids());d=sum(self.store.status(k)=='done' for k in self.store.by_id)
        self.counters.setText(tr(f'Найдено: {self.proxy.rowCount()}/{n}   •   Активно: {a}   •   Выполнено: {d}'))
    def on_status_changed(self,key):
        self.proxy.refresh_filter();self.update_counters()
        if not self.table.currentIndex().isValid():
            self.current_id=None
            if self.proxy.rowCount():self.table.selectRow(0)
        self.update_detail()
    def current(self):return self.store.by_id.get(self.current_id)
    def set_current_status(self,status):
        q=self.current()
        if q:
            try:self.store.set_status(q['id'],status)
            except (OSError,ValueError) as e:QMessageBox.warning(self,tr('Не удалось сохранить статус'),str(e))
    def update_detail(self):
        q=self.current();self.objectives.clear();self.map_combo.blockSignals(True);self.map_combo.clear()
        for k,b in self.state_buttons.items():b.setEnabled(bool(q) and self.store.status(q['id'])!=k)
        self.map_btn.setEnabled(bool(q and q['geo']));self.wiki_btn.setEnabled(bool(q and q['url']))
        if not q:
            self.objectives.set_online_sources(None)
            self.name.setText(tr('Нет выбранного задания'));self.english.clear();self.info.clear();self.reqs.clear();self.coverage.clear();self.map_combo.blockSignals(False);self.update_mini();return
        self.name.setText(quest_name(q));self.english.setText(secondary_name(q))
        scope=', '.join(map_name(self.store.data['maps'][m]) for m in q['maps']) if q['maps'] else tr('Арена' if q.get('arena') else 'Любая локация')
        self.info.setText(tr(f"{q['trader']}  •  Уровень: {q['level'] or '—'}  •  {STATUSES[self.store.status(q['id'])]}")+'  •  '+scope)
        g=self.guides.get(q['id']);verified=self.guides.verified.get(q['id'])
        self.coverage.setText(tr('Проверенное прохождение') if verified else tr('Цели задания · без подробного маршрута'))
        self.render_current_guide()
        names=[quest_name(self.store.by_id[k]) for k in q['requirements'] if k in self.store.by_id]
        self.reqs.setText(tr('Предшествующие задания: ')+', '.join(names) if names else tr('Предшествующие задания в базе не указаны.'))
        for k,n in q['geo'].items():self.map_combo.addItem(tr(f"{map_name(self.store.data['maps'].get(k,k))} · {n} точек"),k)
        if not q['geo']:self.map_combo.addItem(tr('Любая локация' if q.get('any_location') else ('Арена' if q.get('arena') else 'У задания нет координат в базе')),None)
        self.map_combo.blockSignals(False);self.update_mini()
    def update_mini(self,*_):
        q=self.current();mid=self.map_combo.currentData()
        points=self.mini.show_quest(mid,q['id'] if q else None)
        if self.known_levels_first:self.mini.setVisible(bool(points))
        if not points:self.mini_info.setText(tr('Любая локация · конкретные точки не требуются.' if q and q.get('any_location') else 'Нет нанесённых точек.'));return
        names=landmarks(points,4)
        self.mini_info.setText(tr(f'{len(points)} точек')+(tr(' · ориентиры: ')+names if names else '')+tr(' · вид сверху'))
    def refresh_gallery(self):
        scroll=self.objectives.verticalScrollBar().value();self.render_current_guide();self.objectives.verticalScrollBar().setValue(scroll)
    def render_current_guide(self):
        q=self.current()
        if not q:return
        orientations={}
        for mid in q['geo']:
            m=self.mini.maps.get(mid)
            if not m:continue
            places=landmarks([p for p in m['quests'] if p['task']==q['id']])
            if places:orientations[m['name']]=places
        self.objectives.setHtml(render_guide(self.guides.get(q['id']),self.guides.verified.get(q['id']),self.stash_provider() if self.stash_provider else None,set(self.store.data['maps'].values()),orientations,self.expanded_variants,self.objectives.photo_html(self.store,q,self.guides.verified.get(q['id']),self.guides.photo_pages.get(q['id']))))
    def guide_link(self,url):
        if url.toString()=='navigator:prep-variants':
            self.expanded_variants=not self.expanded_variants;self.render_current_guide()
        elif url.toString()=='navigator:online-photos':
            self.objectives.online_enabled=not self.objectives.online_enabled;self.render_current_guide()
        elif url.toString()=='navigator:photos':
            q=self.current()
            if q:
                PhotoDialog(self,self.store,q,self.guides.verified.get(q['id'])).exec();self.render_current_guide()
        elif url.scheme() in ('https','http'):QDesktopServices.openUrl(url)
    def open_map(self):
        q=self.current();mid=self.map_combo.currentData()
        if q and mid:self.show_map.emit(mid,q['id'])
    def open_wiki(self):
        q=self.current()
        if q and q['url']:QDesktopServices.openUrl(QUrl(q['url']))
