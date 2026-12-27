"""Temporary, local season overview. No background requests."""
from PySide6.QtCore import Qt,QUrl,QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import *
from i18n import english,map_name,quest_name
from season_content import *
from catalog_data import maps_for

def bi(ru,en):return en if english() else ru
def label(text,name=None):
    w=QLabel(text);w.setWordWrap(True)
    if name:w.setObjectName(name)
    return w
def link(text,url):
    b=QPushButton(text);b.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(url)));return b

class SeasonPage(QWidget):
    def __init__(self,window):
        super().__init__(window);self.window=window;self.store=window.quest_store
        outer=QVBoxLayout(self);outer.setContentsMargins(16,12,16,12)
        top=QHBoxLayout();top.addWidget(label('UNTAR CONTROL · '+bi('СЕЗОН 02','SEASON 02'),'heading'),1)
        self.counter=label('','metric');self.counter.setWordWrap(False);top.addWidget(self.counter);outer.addLayout(top)
        outer.addWidget(label(bi('26.12.2026 — 30.06.2027 (ориентир по данным игры; точное время не подтверждено).','26 Dec 2026 – 30 Jun 2027 (reported in-game date; exact time unconfirmed).'),'muted'))
        self.progress=QProgressBar();self.progress.setRange(0,(END-START).days);self.progress.setTextVisible(False);outer.addWidget(self.progress)
        tabs=QTabWidget();outer.addWidget(tabs,1)
        def panel(title):
            scroll=QScrollArea();scroll.setWidgetResizable(True);w=QWidget();layout=QVBoxLayout(w);layout.setContentsMargins(12,12,12,12);scroll.setWidget(w);tabs.addTab(scroll,title);return layout
        ql=panel(bi('Задания','Quests'))
        ql.addWidget(label(bi('Миротворец · только PvP Season','Peacekeeper · PvP Season only'),'section'))
        if self.store.mode!=SEASON:ql.addWidget(label(bi('Для статусов сезонных заданий выбери PvP Season в настройках и перезапусти приложение.','Switch to PvP Season in Settings and restart to track seasonal tasks.')))
        self.quest_buttons=[] 
        for t in TASKS:
            if SEASON not in t['modes'] or 'regular' in t['modes']:continue
            self.add_task(ql,t)
        ql.addWidget(label(bi('Следующие задания: цели и порядок уточняются','Later tasks: objectives and order pending'),'section'))
        ql.addWidget(label(' · '.join(PENDING),'muted'))
        ql.addWidget(label(bi('Егерь · во всех режимах','Jaeger · all modes'),'section'))
        for t in TASKS:
            if 'regular' in t['modes']:self.add_task(ql,t)
        ql.addWidget(link(bi('Новая локация: условия доступа','New location: access guide'),GUIDING));ql.addStretch()
        dl=panel(bi('Документы','Documents'))
        dl.addWidget(label(bi('Боевой пропуск общий для PvP, PvE и Season. Выбери активный пропуск Season 2, проверяй дневной лимит и эвакуируйся с документами.','The pass is shared across all modes. Activate Season 2, check the daily limit, and extract with documents.')))
        dl.addWidget(label(bi('Подтверждённые типы по локациям; точные спавны Season 2 ещё уточняются. Личные точки можно добавить на карте.','Known document types by map; precise Season 2 spawns are still being verified. Add personal pins on the map.'),'muted'))
        for m in maps_for(self.store.mode)['maps']:
            docs=documents_for(m['key'])
            if not docs:continue
            row=QHBoxLayout();row.addWidget(label(map_name(m['name'])+' · '+', '.join(e if english() else r for r,e in docs)),1)
            b=QPushButton(bi('Карта','Map'));b.clicked.connect(lambda _=False,k=m['id']:self.open_map(k));row.addWidget(b);dl.addLayout(row)
        dl.addWidget(link(bi('Карта спавнов сообщества (проверяй сезон)','Community spawn map (verify season)'),DOC_MAP))
        dl.addWidget(link(bi('Список документации и наград','Document types and rewards'),DOCS));dl.addStretch()
        rl=panel(bi('Правила UNTAR','UNTAR rules'))
        rl.addWidget(label(bi('Правила относятся к сезонным рейдам.','These rules apply to seasonal raids.'),'section'))
        for ru,en in RULES:rl.addWidget(label('• '+bi(ru,en)))
        rl.addWidget(link(bi('Официальные изменения 1.4.0.0','Official patch notes 1.4.0.0'),PATCH))
        rl.addWidget(link(bi('Источник даты окончания','End-date source'),DATE_SOURCE));rl.addStretch()
        self.store.changed.connect(lambda _=None:self.refresh_status());self.refresh_status();self.tick()
    def add_task(self,layout,t):
        row=QHBoxLayout();q=next((q for q in self.store.by_id.values() if entry_for(q)==t),None)
        heading=t['en'] if english() else t['ru']
        if t['quality']=='preliminary':heading+=' · '+bi('уточняется','provisional')
        row.addWidget(label(heading),1)
        if q:
            b=QPushButton();b.clicked.connect(lambda _=False,k=q['id']:self.window.open_card(k));row.addWidget(b);self.quest_buttons.append((q['id'],b))
        else:row.addWidget(link(bi('Источник','Guide'),t['sources'][0]))
        layout.addLayout(row)
    def refresh_status(self):
        for key,b in self.quest_buttons:
            status=self.store.status(key)
            b.setText(bi({'new':'Открыть','active':'Активно','done':'Выполнено'}[status],{'new':'Open','active':'Active','done':'Done'}[status]))
    def tick(self):
        self.counter.setText(bi(f'≈ {remaining_days()} дн. до конца',f'≈ {remaining_days()} days remaining'))
        self.progress.setValue(max(0,min(self.progress.maximum(),(date.today()-START).days)))
    def open_map(self,key):
        self.window.open_maps();w=self.window.raid_window
        idx=w.map_combo.findData(key)
        if idx>=0:w.map_combo.setCurrentIndex(idx);w.season_layer.setChecked(True)
