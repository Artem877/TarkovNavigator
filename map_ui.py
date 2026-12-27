from i18n import tr,english,quest_name,secondary_name,map_name,trader_name
import json,math,xml.etree.ElementTree as ET
from pathlib import Path
from PySide6.QtCore import Qt,QPointF,QRectF,QUrl,QByteArray,QStandardPaths,Signal
from PySide6.QtGui import QColor,QPen,QBrush,QFont,QPainter,QPixmap,QPolygonF,QTransform,QDesktopServices
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import *
from route_model import *
from quest_model import matches
from catalog_data import maps_for,progress_name,MODES
from spawn_groups import groups,landmark_name
from theme import brand_header,app_icon
from season_content import active as season_active,documents_for
from season_pins import DocumentPins,approximate_areas,unproject
BASE=Path(__file__).resolve().parent
DATA=json.loads((BASE/'map_index.json').read_text(encoding='utf-8'))
PROFILE=Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))/'raid_progress.json'
COLORS={'spawn':'#67b7ff','exit':'#90e3a8','quest':'#ffc66d','done':'#82928c','route':'#c4f9d1'}
def small(s):
 l=QLabel(s);l.setWordWrap(True);l.setStyleSheet('color:#a5b5ad');return l
def btn(s,fn):
 b=QPushButton(s);b.clicked.connect(fn);return b
class MapView(QGraphicsView):
    marker=Signal(str,str)
    map_clicked=Signal(QPointF)
    def __init__(self):
        super().__init__();self.scene_obj=QGraphicsScene(self);self.setScene(self.scene_obj);self.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag);self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse);self.setBackgroundBrush(QColor('#101820'));self.setMinimumSize(350,300)
        self.down=None
    def wheelEvent(self,e):
        f=1.2 if e.angleDelta().y()>0 else 1/1.2
        if .15<self.transform().m11()*f<25:self.scale(f,f)
    def mousePressEvent(self,e):self.down=e.position();super().mousePressEvent(e)
    def mouseReleaseEvent(self,e):
        picked=None
        if e.button()==Qt.LeftButton and self.down is not None and (self.down-e.position()).manhattanLength()<6:
            pt=e.position().toPoint()
            hits=[i for i in self.items(QRectF(pt.x()-5,pt.y()-5,10,10).toRect()) if i.data(0) is not None and isinstance(i,QGraphicsEllipseItem)]
            if hits:
                item=min(hits,key=lambda i:(self.mapFromScene(i.mapToScene(i.rect().center()))-pt).manhattanLength())
                picked=(item.data(0),item.data(1))
            else:
                for item in self.items(pt):
                    if item.data(0) is not None:picked=(item.data(0),item.data(1));break
        self.down=None
        super().mouseReleaseEvent(e)
        if picked:self.marker.emit(*picked)
        elif e.button()==Qt.RightButton:self.map_clicked.emit(self.mapToScene(e.position().toPoint()))
    def fit_map(self):
        if not self.scene_obj.sceneRect().isEmpty():self.fitInView(self.scene_obj.sceneRect(),Qt.KeepAspectRatio)

class RaidWindow(QMainWindow):
    def __init__(self,parent=None,quest_store=None,stash_provider=None):
        super().__init__(parent);self.quest_store=quest_store;self.stash_provider=stash_provider;self.prep_dialog=None;self.prep_guides=None;self.setWindowTitle(tr('Tarkov Navigator · Карты и план рейда'));self.resize(1450,900);self.setMinimumSize(1050,620);self.setWindowIcon(app_icon())
        self.mode=quest_store.mode if quest_store is not None else 'regular';self.data=maps_for(self.mode);self.profile=PROFILE if self.mode=='regular' else PROFILE.with_name(progress_name('raid_progress',self.mode))
        self.doc_pins=DocumentPins((quest_store.path.parent if quest_store else self.profile.parent)/'untar_document_pins.json');self._season_frame=None
        self.m=None;self.route=[];self.checked=set();self.completed=set();self._mapcache={};self._pointcache={};self._walkcache={};self._pathcache={}
        try:self.completed=set(json.loads(self.profile.read_text(encoding='utf-8')).get('completed',[]))
        except (OSError,ValueError):pass
        root=QWidget();self.setCentralWidget(root);layout=QVBoxLayout(root);layout.setContentsMargins(15,15,15,15)
        header=QHBoxLayout();header.addWidget(brand_header(tr('Планирование рейда'),'TARKOV NAVIGATOR'),1);header.addWidget(btn(tr('Дерево квестов'),self.open_tree));header.addWidget(btn(tr('Источник карты'),self.open_source));layout.addLayout(header)
        top=QHBoxLayout()
        self.map_combo=QComboBox()
        for m in self.data['maps']:self.map_combo.addItem(map_name(m['name']),m['id'])
        self.map_combo.setCurrentIndex(next(i for i,m in enumerate(self.data['maps']) if m['key']=='woods'))
        top.addWidget(QLabel(tr('Локация')));top.addWidget(self.map_combo)
        self.side=QComboBox();self.side.addItem(tr('ЧВК'),'pmc');self.side.addItem(tr('Дикий'),'scav');top.addWidget(self.side)
        top.addStretch();layout.addLayout(top)
        layout.addWidget(small(tr(f"Данные Tarkov.dev · {MODES[self.mode]} · снимок {self.data['snapshot']} · только ручной выбор, без связи с игрой")))
        splitter=QSplitter();layout.addWidget(splitter,1)
        left=QWidget();ll=QVBoxLayout(left);ll.setContentsMargins(3,3,3,3)
        section=QLabel(tr('Точки рейда'));section.setObjectName('section');ll.addWidget(section)
        ll.addWidget(QLabel(tr('1. Известная точка появления')));self.spawn=QComboBox();self.spawn.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);self.spawn.setMinimumContentsLength(12);ll.addWidget(self.spawn)
        self.exact_spawns=QCheckBox(tr('Отдельные точки вместо зон'));ll.addWidget(self.exact_spawns)
        self.spawn_hint=small('');ll.addWidget(self.spawn_hint)
        ll.addWidget(QLabel(tr('2. Доступный выход в рейде')));self.exit=QComboBox();self.exit.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);self.exit.setMinimumContentsLength(12);ll.addWidget(self.exit)
        self.confirm=QCheckBox(tr('Выход доступен (проверено)'));ll.addWidget(self.confirm)
        ll.addWidget(small(tr('Выбери спавн и выход на карте или из списка.')))
        ll.addWidget(QLabel(tr('3. Квестовые цели')));self.search=QLineEdit();self.search.setPlaceholderText(tr('Поиск по названию квеста…'));ll.addWidget(self.search)
        self.only_active=QCheckBox(tr('Только мои активные задания'));self.only_active.setChecked(bool(quest_store and quest_store.active_ids()));ll.addWidget(self.only_active)
        bulk=btn(tr('Добавить активные цели'),self.select_active_goals);bulk.setToolTip(tr('Явно добавить обязательные активные цели. Если спавн выбран, для альтернативных точек добавится ближайшая.'));ll.addWidget(bulk)
        self.only_active.setToolTip(tr('Только фильтр списка и карты. Отмечай нужные цели вручную. Кнопка «Добавить активные цели» выбирает их сразу, если это нужно.'))
        ll.addWidget(small(tr('Отметь нужные цели в списке или на карте. По умолчанию ничего не выбрано.')))
        self.only_unfinished=QCheckBox(tr('Скрыть посещённые цели'));self.only_unfinished.setChecked(True);ll.addWidget(self.only_unfinished)
        self.qlist=QListWidget();self.qlist.setWordWrap(True);self.qlist.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.qlist.setResizeMode(QListWidget.Adjust);self.qlist.setMinimumHeight(90);ll.addWidget(self.qlist,1)
        ll.addWidget(btn(tr('Посещена / вернуть цель'),self.toggle_done));ll.addWidget(btn(tr('Описание квеста'),self.quest_link))
        ll.addWidget(btn(tr('Сбросить выбор'),self.clear_checked));self.experimental=QCheckBox(tr('Обход опасных зон (эксп.)'));self.experimental.setToolTip(tr('Грубое приближение по цветам карты, только на открытых локациях. Не навигационная сетка игры.'));self.experimental.toggled.connect(self.invalidate);ll.addWidget(self.experimental);self.calc=btn(tr('Построить план маршрута'),self.calculate);self.calc.setObjectName('primary')
        left_scroll=QScrollArea();left_scroll.setWidgetResizable(True);left_scroll.setWidget(left);left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);left_scroll.setMinimumWidth(265)
        left_panel=QWidget();left_panel_layout=QVBoxLayout(left_panel);left_panel_layout.setContentsMargins(0,0,0,0);left_panel_layout.addWidget(left_scroll,1);left_panel_layout.addWidget(self.calc);splitter.addWidget(left_panel)
        middle=QWidget();ml=QVBoxLayout(middle);ml.setContentsMargins(2,2,2,2)
        bar=QHBoxLayout();self.map_kind=QLabel();self.map_kind.setWordWrap(True);bar.addWidget(self.map_kind,1)
        for t,fn in [('−',lambda:self.view.scale(.8,.8)),('+',lambda:self.view.scale(1.25,1.25)),(tr('Вся карта'),lambda:self.view.fit_map())]:bar.addWidget(btn(t,fn))
        ml.addLayout(bar);self.view=MapView();ml.addWidget(self.view,1)
        flags=QHBoxLayout();self.show_spawns=QCheckBox(tr('Спавны'));self.show_spawns.setChecked(True);self.show_exits=QCheckBox(tr('Выходы'));self.show_exits.setChecked(True);self.show_quests=QCheckBox(tr('Цели'));self.show_quests.setChecked(self.only_active.isChecked());self.show_hazards=QCheckBox(tr('Риски'));self.show_hazards.setChecked(True)
        for w in [self.show_spawns,self.show_exits,self.show_quests,self.show_hazards]:flags.addWidget(w);w.toggled.connect(lambda _:self.render())
        self.season_layer=QCheckBox('UNTAR / Season 2');flags.addWidget(self.season_layer);self.season_layer.toggled.connect(lambda _:self.render())
        ml.addLayout(flags)
        self.season_hint=small('');ml.addWidget(self.season_hint)
        self.view.map_clicked.connect(self.add_document_pin)
        ml.addWidget(small(tr('Синие — спавны · зелёные — выходы · жёлтые — квесты · красное — известные опасные зоны. Колесо: масштаб; перетаскивание: панорама.')))
        splitter.addWidget(middle)
        right=QWidget();rl=QVBoxLayout(right);rl.setContentsMargins(5,3,5,3)
        self.prep_btn=btn(tr('Подготовка к рейду (0)'),self.open_preparation);self.prep_btn.setObjectName('primary');section=QLabel(tr('План посещения'));section.setObjectName('section');rl.addWidget(section);self.summary=QLabel(tr('Выбери точки и построй план.'));self.summary.setWordWrap(True);self.summary.setStyleSheet('color:#a8d7b4;font-weight:600');rl.addWidget(self.summary)
        self.order=QListWidget();self.order.setWordWrap(True);rl.addWidget(self.order,1);rl.addWidget(btn(tr('Копировать план'),self.copy_plan));rl.addWidget(btn(tr('Отметить точку плана'),self.mark_from_plan))
        rl.addWidget(small(tr('Пунктир — порядок посещения. Сплошная линия (эксп.) — грубый обход воды и известных зон по цветам карты. Стены, двери, высоты и враги не моделируются. Условия выхода проверь в игре.')))
        self.credit=small('');rl.addWidget(self.credit);right_scroll=QScrollArea();right_scroll.setWidgetResizable(True);right_scroll.setWidget(right);right_scroll.setMinimumWidth(242);right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        right_panel=QWidget();right_panel_layout=QVBoxLayout(right_panel);right_panel_layout.setContentsMargins(0,0,0,0);right_panel_layout.addWidget(self.prep_btn);right_panel_layout.addWidget(right_scroll,1);splitter.addWidget(right_panel);splitter.setSizes([335,825,280])
        self.map_combo.currentIndexChanged.connect(self.change_map);self.side.currentIndexChanged.connect(self.change_map)
        self.exact_spawns.toggled.connect(self.toggle_spawn_mode);self.spawn.currentIndexChanged.connect(self.spawn_changed);self.exit.currentIndexChanged.connect(self.exit_changed);self.confirm.toggled.connect(self.invalidate)
        self.search.textChanged.connect(self.refresh_list);self.only_unfinished.toggled.connect(self.refresh_list);self.only_unfinished.toggled.connect(lambda _:self.render())
        self.qlist.itemChanged.connect(self.quest_checked);self.view.marker.connect(self.marker_clicked)
        self.only_active.toggled.connect(self.active_filter_changed)
        if self.quest_store:self.quest_store.changed.connect(self.quest_status_changed)
        self.change_map();self.update_season_controls()
    def update_season_controls(self):
        on=season_active()
        if not on and self.season_layer.isChecked():self.season_layer.setChecked(False)
        self.season_layer.setVisible(on);self.season_hint.setVisible(on and self.season_layer.isChecked())
    def add_document_pin(self,pt):
        if not season_active() or not self.season_layer.isChecked() or not self._season_frame or not documents_for(self.m['key']):return
        x0,y0,scale,W,H=self._season_frame
        if not (0<=pt.x()<=W and 0<=pt.y()<=H):return
        label,ok=QInputDialog.getText(self,'Personal document spawn' if english() else 'Личный спавн документа','Document type and landmark (your observation)' if english() else 'Тип документа и ориентир (твоя проверка)')
        if ok and label.strip():
            try:self.doc_pins.add(self.m['id'],label,unproject(x0+pt.x()/scale,y0+pt.y()/scale,self.m['rotation']));self.render()
            except (OSError,ValueError) as exc:QMessageBox.warning(self,'Error',str(exc))
    def selected_goals(self):
        return [q for q in self.m['quests'] if q['id'] in self.checked] if self.m else []
    def open_tree(self):
        parent=self.parent()
        if parent and hasattr(parent,'open_tree'):
            picked=self.selected_quest();parent.open_tree(picked['task'] if picked else '')
    def preparation_data(self):
        from guide_model import GuideStore
        from prep_model import checklist
        if self.prep_guides is None:
            parent=self.parent()
            self.prep_guides=parent.quest_page.guides if parent and hasattr(parent,'quest_page') else GuideStore(self.mode)
        return checklist(self.selected_goals(),self.m['name'],{m['name'] for m in self.data['maps']},self.quest_store,self.prep_guides)
    def refresh_preparation(self):
        self.prep_btn.setText(tr(f'Подготовка к рейду ({len({q["task"] for q in self.selected_goals()})})'))
        if self.prep_dialog is not None and self.prep_dialog.isVisible():
            self.prep_dialog.update_plan(self.preparation_data(),self.stash_provider() if self.stash_provider else None,(self.m['id'],self.side.currentData()))
    def open_preparation(self):
        if self.quest_store is None:return
        from prep_ui import PreparationDialog
        if self.prep_dialog is None:self.prep_dialog=PreparationDialog(self)
        self.prep_dialog.update_plan(self.preparation_data(),self.stash_provider() if self.stash_provider else None,(self.m['id'],self.side.currentData()))
        self.prep_dialog.show();self.prep_dialog.raise_()
    def closeEvent(self,e):
        if self.prep_dialog is not None:self.prep_dialog.close()
        super().closeEvent(e)
    def open_source(self):QDesktopServices.openUrl(QUrl(self.m['url']))
    def faction_ok(self,s):return self.side.currentData() in s['sides'] or 'all' in s['sides']
    def change_map(self,*_):
        self.m=next(m for m in self.data['maps'] if m['id']==self.map_combo.currentData());self.experimental.blockSignals(True);self.experimental.setEnabled(self.m['key'] in ('woods','customs','shoreline','lighthouse'));self.experimental.setChecked(False);self.experimental.blockSignals(False);self.route=[];self.checked=set();self.confirm.blockSignals(True);self.confirm.setChecked(False);self.confirm.blockSignals(False)
        self.raw_spawns=[s for s in self.m['spawns'] if self.faction_ok(s)]
        self.spawn_groups=groups(self.raw_spawns,self.m['key'],self.m['rotation'])
        self.populate_spawns()
        self.exit.blockSignals(True);self.exit.clear();self.exit.addItem(tr('Выбрать выход…'),None)
        for row in self.m['exits']:
            if row['faction'] in (self.side.currentData(),'shared'):self.exit.addItem(tr(row['name'])+(tr(' · механизм') if row.get('switch') else ''),row['id'])
        self.exit.blockSignals(False)
        self.search.blockSignals(True);self.search.clear();self.search.blockSignals(False);
        self.refresh_list();self.order.clear();self.summary.setText(tr('Выбери точки и построй план.') if self.exit.count()>1 else tr('В базе нет доступных выходов этого типа. Расчёт недоступен.'))
        self.render(fit=True)
    def populate_spawns(self,previous=None):
        self.spawn.blockSignals(True);self.spawn.clear();self.spawn.addItem(tr('Выбрать точку / район…'),None)
        if self.exact_spawns.isChecked():
            self.visible_spawns=sorted([dict(p,name=landmark_name(p.get('landmark',''))+' · '+p['name'].split(' · ')[0]) for p in self.raw_spawns],key=lambda p:p['name'].casefold())
        else:
            self.visible_spawns=self.spawn_groups
            if previous:
                previous=next((g['id'] for g in self.spawn_groups if any(p['id']==previous for p in g['members'])),None)
        for p in self.visible_spawns:
            n=len(p.get('members',[]))
            self.spawn.addItem(p['name']+(tr(f' ({n} точек)') if n>1 else ''),p['id'])
        if previous and self.spawn.findData(previous)>=0:self.spawn.setCurrentIndex(self.spawn.findData(previous))
        self.spawn.blockSignals(False)
        self.spawn_hint.setText(tr(f'{len(self.spawn_groups)} районов / {len(self.raw_spawns)} исходных точек. В зоне используется реальная опорная точка.'))
    def toggle_spawn_mode(self,*_):
        self.populate_spawns(self.spawn.currentData());self.spawn_changed()
    def spawn_name(self,p):
        return next((s['name'] for s in self.visible_spawns if s['id']==p['id']),p['name'])
    def active_ids(self):
        return self.quest_store.active_ids() if self.quest_store else set()
    def quest_visible(self,q):
        return not self.only_active.isChecked() or q['task'] in self.active_ids()
    def add_active_selection(self,fill_alternatives=True):
        active=self.active_ids()
        eligible=[q for q in self.m['quests'] if q['task'] in active and not q['optional'] and self.qkey(q) not in self.completed]
        for q in eligible:
            if not q['alternative']:self.checked.add(q['id'])
        spawn=self.get('spawn',self.spawn.currentData())
        if spawn and fill_alternatives:
            groups={}
            for q in eligible:
                if q['alternative']:groups.setdefault(q['objective'],[]).append(q)
            for objective,options in groups.items():
                if any(q['alternative'] and q['objective']==objective and self.qkey(q) in self.completed for q in self.m['quests']):continue
                if any(q['id'] in self.checked for q in options):continue
                nearest=min(options,key=lambda q:dist(spawn['pos'],q['pos']))
                self.checked.add(nearest['id'])
    def spawn_changed(self,*_):
        # Spawn selection never inserts quest objectives into a manual plan.
        self.refresh_list();self.invalidate()
    def restrict_to_active(self):
        self.checked.intersection_update(q['id'] for q in self.m['quests'] if q['task'] in self.active_ids())
    def select_active_goals(self):
        # This is an explicit bulk action, not the filter or default behaviour.
        self.only_active.blockSignals(True);self.only_active.setChecked(True);self.only_active.blockSignals(False)
        self.show_quests.blockSignals(True);self.show_quests.setChecked(True);self.show_quests.blockSignals(False)
        self.restrict_to_active()
        self.add_active_selection();self.refresh_list();self.invalidate()
    def active_filter_changed(self,checked):
        if checked:
            self.show_quests.blockSignals(True);self.show_quests.setChecked(True);self.show_quests.blockSignals(False)
            self.restrict_to_active()
        self.refresh_list();self.invalidate()
    def quest_status_changed(self,key):
        if not key:
            self.checked.difference_update(q['id'] for q in self.m['quests'] if self.quest_store.status(q['task'])=='done')
        elif self.quest_store.status(key)!='active':
            self.checked.difference_update(q['id'] for q in self.m['quests'] if q['task']==key)
        if self.only_active.isChecked():self.restrict_to_active()
        self.refresh_list();self.invalidate()
    def focus_quest(self,map_id,quest_id):
        idx=self.map_combo.findData(map_id)
        if idx<0:return
        self.map_combo.setCurrentIndex(idx)
        active=quest_id in self.active_ids()
        self.only_active.setChecked(active)
        q=self.quest_store.by_id.get(quest_id) if self.quest_store else None
        if q:self.search.setText(quest_name(q))
        self.show_quests.setChecked(True)
        self.refresh_list();self.render(fit=True)
    def exit_changed(self,*_):
        self.confirm.blockSignals(True);self.confirm.setChecked(False);self.confirm.blockSignals(False);self.invalidate()
    def invalidate(self,*_):
        self.route=[];self.order.clear();self.summary.setText(tr('План не рассчитан. Выбери точки / пересчитай маршрут.'));self.render()
    def qkey(self,q):return self.m['id']+':'+q['id']
    def goal_name(self,q):
        catalog=self.quest_store.by_id.get(q['task'],{}) if self.quest_store else {}
        return quest_name(catalog) if catalog else q['title']
    def quest_label(self,q):
        return f"{self.goal_name(q)} · {tr(q['label'])}"+(f" · {landmark_name(q['landmark'])}" if q['landmark'] else '')+(tr(' · необяз.') if q['optional'] else '')
    def refresh_list(self,*_):
        current=self.qlist.currentItem();selected=current.data(Qt.UserRole) if current else None;self.qlist.blockSignals(True);self.qlist.clear();search=self.search.text().casefold()
        for q in sorted(self.m['quests'],key=lambda x:(x['title'].casefold(),x['id'])):
            done=self.qkey(q) in self.completed
            if not self.quest_visible(q):continue
            catalog=self.quest_store.by_id.get(q['task'],{}) if self.quest_store else {}
            if (done and self.only_unfinished.isChecked()) or not matches(search,self.quest_label(q),catalog.get('en',''),catalog.get('ru',''),q.get('landmark','')):continue
            row=QListWidgetItem(('✓ ' if done else '')+self.quest_label(q));row.setData(Qt.UserRole,q['id']);row.setFlags(row.flags()|Qt.ItemIsUserCheckable);row.setCheckState(Qt.Checked if q['id'] in self.checked else Qt.Unchecked);row.setToolTip(tr(f"{q['trader']} · уровень {q['level']} · высота {q['pos'][1]:.1f}\n")+self.quest_label(q));self.qlist.addItem(row)
            if q['id']==selected:self.qlist.setCurrentItem(row)
        self.qlist.blockSignals(False);self.refresh_preparation()
    def quest_checked(self,row):
        key=row.data(Qt.UserRole);q=self.get('quest',key)
        if row.checkState()==Qt.Checked:
            if q['alternative']:
                self.checked.difference_update(x['id'] for x in self.m['quests'] if x['objective']==q['objective'] and x['alternative'])
            self.checked.add(key)
        else:self.checked.discard(key)
        self.refresh_list();self.invalidate()
    def clear_checked(self):self.checked.clear();self.refresh_list();self.invalidate()
    def get(self,typ,key):
        return next((x for x in self.m[{'spawn':'spawns','exit':'exits','quest':'quests'}[typ]] if x['id']==key),None)
    def marker_clicked(self,typ,key):
        if typ=='document':
            row=next((x for x in self.doc_pins.rows if x['id']==key),None)
            if row and QMessageBox.question(self,'Personal pin' if english() else 'Личная отметка',row['label']+'\n'+('Remove this personal pin?' if english() else 'Удалить эту личную отметку?'))==QMessageBox.Yes:
                try:self.doc_pins.remove(key);self.render()
                except OSError as exc:QMessageBox.warning(self,'Error',str(exc))
            return
        if typ in ('spawn','exit'):
            cb=self.spawn if typ=='spawn' else self.exit;idx=cb.findData(key)
            if idx!=-1:cb.setCurrentIndex(idx)
        else:
            q=self.get('quest',key)
            if key in self.checked:self.checked.remove(key)
            else:
                if q['alternative']:self.checked.difference_update(x['id'] for x in self.m['quests'] if x['objective']==q['objective'] and x['alternative'])
                self.checked.add(key)
            self.refresh_list();self.invalidate()
    def selected_quest(self):
        row=self.qlist.currentItem();return self.get('quest',row.data(Qt.UserRole)) if row else None
    def quest_link(self):
        q=self.selected_quest()
        if q and q['url']:QDesktopServices.openUrl(QUrl(q['url']))
    def save_progress(self):
        try:
            self.profile.parent.mkdir(parents=True,exist_ok=True);tmp=self.profile.with_suffix('.tmp');tmp.write_text(json.dumps({'completed':sorted(self.completed)},ensure_ascii=False),encoding='utf-8');tmp.replace(self.profile)
        except OSError as e:QMessageBox.warning(self,tr('Не удалось сохранить прогресс'),str(e))
    def toggle_done(self):
        q=self.selected_quest()
        if q:
            self.mark_done(q)
    def mark_done(self,q):
        key=self.qkey(q)
        if key in self.completed:self.completed.remove(key)
        else:self.completed.add(key);self.checked.discard(q['id'])
        self.save_progress();self.refresh_list();self.invalidate()
    def mark_from_plan(self):
        row=self.order.currentItem()
        if row:
            key=row.data(Qt.UserRole)
            if key and (q:=self.get('quest',key)):self.mark_done(q)
    def calculate(self):
        a=self.get('spawn',self.spawn.currentData());b=self.get('exit',self.exit.currentData())
        if not a or not b or not self.confirm.isChecked():return QMessageBox.information(self,tr('Планирование'),tr('Выбери известный спавн, выход и подтверди его доступность.'))
        quests=self.selected_goals()
        order=order_route(a['pos'],[q['pos'] for q in quests],b['pos'])
        self.route=[('spawn',a)]+[('quest',quests[i]) for i in order]+[('exit',b)]
        points=[q['pos'] for _,q in self.route];d=length(points)
        risky=sum(any(intersects(p,q,h['outline']) for h in self.m['hazards']) for p,q in zip(points,points[1:]))
        self.summary.setText(tr(f'{len(quests)} целей · {d:.0f} м по прямым отрезкам\n')+(tr(f'⚠ {risky} отрезков пересекают известные опасные зоны!') if risky else tr('Пересечений с известными зонами не найдено. Это не гарантия безопасности.')))
        self.order.clear()
        for n,(typ,q) in enumerate(self.route):
            name=self.quest_label(q) if typ=='quest' else self.spawn_name(q) if typ=='spawn' else tr(q['name'])
            row=QListWidgetItem(f'{n+1}. '+(tr('Спавн: ') if typ=='spawn' else tr('Выход: ') if typ=='exit' else '')+name)
            if typ=='quest':row.setData(Qt.UserRole,q['id'])
            self.order.addItem(row)
        self.render()
    def copy_plan(self):
        if self.route:QApplication.clipboard().setText(map_name(self.m['name'])+'\n'+self.summary.text()+'\n'+'\n'.join(self.order.item(i).text() for i in range(self.order.count())))
    def ground_pixmap(self):
        svg=self.m['svg'];layer=self.m['layer'];key=(svg,layer)
        if not svg or not (BASE/'maps'/svg).exists():return None
        if key in self._mapcache:return self._mapcache[key]
        try:
            # Keep source SVG unchanged. Render only ground group when available.
            tree=ET.parse(BASE/'maps'/svg);r=tree.getroot();groups=[g for g in r if g.tag.split('}')[-1]=='g' and g.get('id')]
            if any(g.get('id')==layer for g in groups):
                for g in groups:
                    if g.get('id')!=layer and g.get('data-keep-with-group')!=layer:r.remove(g)
            ET.register_namespace('','http://www.w3.org/2000/svg')
            renderer=QSvgRenderer(QByteArray(ET.tostring(r,encoding='utf-8')))
            if not renderer.isValid():return None
            sz=renderer.viewBoxF();ratio=sz.width()/max(1,sz.height())
            w,h=(1800,int(1800/ratio)) if ratio>=1 else (int(1800*ratio),1800)
            pix=QPixmap(max(1,w),max(1,h));pix.fill(Qt.transparent);p=QPainter(pix);renderer.render(p,QRectF(0,0,w,h));p.end()
            self._mapcache[key]=pix
            while len(self._mapcache)>2:self._mapcache.pop(next(iter(self._mapcache)))
            return pix
        except Exception:return None
    def render(self,fit=False):
        if not self.m:return
        sc=self.view.scene_obj;sc.clear();rot=self.m['rotation']
        bounds=self.m.get('bounds')
        if bounds:
            x0,y0,x1,y1=rotated_bounds(bounds,rot)
        else:
            projected=[project(o['pos'],rot) for k in ('spawns','exits','quests') for o in self.m[k]]
            if not projected:projected=[(0,0),(100,100)]
            x0=min(x for x,y in projected)-10;y0=min(y for x,y in projected)-10;x1=max(x for x,y in projected)+10;y1=max(y for x,y in projected)+10
        scale=1000/max(1,x1-x0,y1-y0);W=(x1-x0)*scale;H=(y1-y0)*scale
        self._season_frame=(x0,y0,scale,W,H) if self.m.get('bounds') else None
        def xy(p):
            x,y=project(p,rot);return QPointF((x-x0)*scale,(y-y0)*scale)
        def rect_from(bounds):
            a,b,c,d=rotated_bounds(bounds,rot);return QRectF((a-x0)*scale,(b-y0)*scale,(c-a)*scale,(d-b)*scale)
        pix=self.ground_pixmap()
        if pix and self.m.get('svgBounds'):
            r=rect_from(self.m['svgBounds']);item=sc.addPixmap(pix);item.setPos(r.topLeft());item.setTransform(QTransform.fromScale(r.width()/pix.width(),r.height()/pix.height()));item.setZValue(-10)
            self.map_kind.setText(tr('Карта сообщества · вид сверху')+(tr(' / базовый этаж') if self.m['layers'] else ''))
        else:
            self.map_kind.setText(tr('Схема координат · карта-изображение недоступна'))
            for n in range(0,int(W)+1,50):sc.addLine(n,0,n,H,QPen(QColor('#293844')))
            for n in range(0,int(H)+1,50):sc.addLine(0,n,W,n,QPen(QColor('#293844')))
        if self.m.get('unmapped'):
            self.map_kind.setText('End of the Line · '+('map data pending' if english() else 'карта и координаты ещё не опубликованы в нашей базе'))
            sc.clear();sc.setSceneRect(QRectF(0,0,500,300));self.credit.setText('Use Source map for access guide.' if english() else 'Открой «Источник карты» для руководства по доступу.');self.season_hint.hide()
            if fit:self.view.fit_map()
            return
        self.credit.setText((tr('Карта: ')+self.m['author']+' / Tarkov.dev · CC BY-NC-SA 4.0\n' if pix else tr('Схема из координат API\n'))+tr('Внешняя карта и источники — кнопка сверху.'))
        if self.show_hazards.isChecked():
            fill=QColor('#f36e69');fill.setAlpha(63)
            for h in self.m['hazards']:
                poly=QPolygonF([xy(p) for p in h['outline']]);ob=sc.addPolygon(poly,QPen(QColor('#da6564'),1),QBrush(fill));ob.setToolTip(tr('Опасная зона: ')+h['type'])
        for label in self.m['labels']:
            p=xy(label['pos']);t=sc.addSimpleText(tr(label['name']),QFont('Segoe UI',8));t.setBrush(QBrush(QColor('#dce5d8')));t.setPos(p.x()-t.boundingRect().width()/2,p.y()-t.boundingRect().height()/2);t.setZValue(-1)
        if self.route:
            costmap=None
            if self.experimental.isChecked() and pix and self.m.get('svgBounds'):
                cachekey=self.m['key']
                if cachekey not in self._walkcache:
                    rr=rect_from(self.m['svgBounds']);step=5;gw=math.ceil(W/step)+1;gh=math.ceil(H/step)+1
                    img=pix.toImage();cost=[0]*(gw*gh)
                    hazard_polys=[QPolygonF([xy(z) for z in h['outline']]) for h in self.m['hazards']]
                    hazard_rects=[poly.boundingRect() for poly in hazard_polys]
                    for iy in range(gh):
                        for ix in range(gw):
                            pt=QPointF(ix*step,iy*step)
                            if not rr.contains(pt):continue
                            px=int((pt.x()-rr.x())/rr.width()*(img.width()-1));py=int((pt.y()-rr.y())/rr.height()*(img.height()-1))
                            col=img.pixelColor(px,py)
                            if col.alpha()<100:continue
                            red,green,blue=col.red(),col.green(),col.blue()
                            if abs(red-74)+abs(green-107)+abs(blue-150)<45:continue
                            if any(r.contains(pt) and poly.containsPoint(pt,Qt.OddEvenFill) for poly,r in zip(hazard_polys,hazard_rects)):continue
                            cost[iy*gw+ix]=1 if abs(red-118)+abs(green-128)+abs(blue-137)<40 else 1.15
                    self._walkcache[cachekey]=(cost,gw,gh,step)
                    while len(self._walkcache)>2:self._walkcache.pop(next(iter(self._walkcache)))
                costmap=self._walkcache[cachekey]
            failed=0;walklen=0.
            for (_,a),(_,b) in zip(self.route,self.route[1:]):
                p,q=xy(a['pos']),xy(b['pos'])
                risk=any(intersects(a['pos'],b['pos'],h['outline']) for h in self.m['hazards'])
                approx=[]
                if costmap:
                    cost,gw,gh,step=costmap
                    pk=(self.m['key'],tuple(a['pos']),tuple(b['pos']))
                    if pk not in self._pathcache:self._pathcache[pk]=grid_path(cost,gw,gh,(round(p.x()/step),round(p.y()/step)),(round(q.x()/step),round(q.y()/step)))
                    approx=self._pathcache[pk]
                    while len(self._pathcache)>128:self._pathcache.pop(next(iter(self._pathcache)))
                if approx:
                    path=[p]+[QPointF(x*step,y*step) for x,y in approx]+[q]
                    for aa,bb in zip(path,path[1:]):
                        walklen+=math.hypot(aa.x()-bb.x(),aa.y()-bb.y())/scale
                        sc.addLine(aa.x(),aa.y(),bb.x(),bb.y(),QPen(QColor('#b2ecad'),2)).setZValue(3)
                else:
                    if costmap:failed+=1
                    pen=QPen(QColor('#ff9c88' if risk else COLORS['route']),3,Qt.DashLine);sc.addLine(p.x(),p.y(),q.x(),q.y(),pen).setZValue(3)
            if costmap:
                base=self.summary.text().split(tr('\nГрубый обход:'))[0]
                self.summary.setText(base+tr(f'\nГрубый обход: {walklen:.0f} м по найденным участкам; {failed} отрезков без обхода (пунктир).'))
        def mark(typ,o,selected=False):
            p=xy(o['pos']);r=9 if selected else (7 if typ=='spawn' else 5.5);color=COLORS['done'] if typ=='quest' and self.qkey(o) in self.completed else COLORS[typ]
            item=sc.addEllipse(p.x()-r,p.y()-r,r*2,r*2,QPen(QColor('#fff' if selected else '#14202c'),2 if selected else 1),QBrush(QColor(color)))
            item.setData(0,typ);item.setData(1,o['id']);item.setZValue(8 if selected else 5)
            item.setToolTip(self.quest_label(o) if typ=='quest' else tr(o['name'])+(tr(f" · {len(o['members'])} исходных точек") if 'members' in o else tr(f" · высота {o['pos'][1]:.1f}")))
            if selected or typ=='exit':
                label=tr(o['name']) if typ!='quest' else self.goal_name(o)
                if len(label)>30:label=label[:28]+'…'
                t=sc.addSimpleText(label,QFont('Segoe UI',8 if selected else 7));t.setBrush(QBrush(QColor('#ffffff' if selected else color)));t.setPos(p.x()+r+2,p.y()-r-5);t.setZValue(9);t.setData(0,typ);t.setData(1,o['id'])
        for s in self.visible_spawns:
            chosen=s['id']==self.spawn.currentData()
            if chosen or (self.show_spawns.isChecked() and self.faction_ok(s)):mark('spawn',s,chosen)
        for e in self.m['exits']:
            chosen=e['id']==self.exit.currentData()
            if chosen or (self.show_exits.isChecked() and e['faction'] in (self.side.currentData(),'shared')):mark('exit',e,chosen)
        for q in self.m['quests']:
            chosen=q['id'] in self.checked
            if self.quest_visible(q) and (chosen or (self.show_quests.isChecked() and (not self.only_unfinished.isChecked() or self.qkey(q) not in self.completed))):mark('quest',q,chosen)
        on=season_active() and self.season_layer.isChecked()
        self.season_hint.setVisible(on)
        if on:
            docs=documents_for(self.m['key'])
            prefix='Document types: ' if english() else 'Типы документов: '
            self.season_hint.setText((prefix+', '.join(e if english() else r for r,e in docs) if docs else ('No confirmed document types' if english() else 'Нет подтверждённых типов документов'))+
                (' · Right click: personal pin; click existing purple pin to remove. Dashed circles: approximate quest areas, not spawns.' if english() else ' · ПКМ: личная точка; клик по фиолетовой — удаление. Пунктир — приблизительные районы квестов, не спавны.'))
            for pos,description in approximate_areas(self.m,self.mode):
                p=xy(pos);r=16;pen=QPen(QColor('#b39cff'),2,Qt.DashLine)
                item=sc.addEllipse(p.x()-r,p.y()-r,r*2,r*2,pen);item.setZValue(4);item.setToolTip(('Approximate area: ' if english() else 'Приблизительный район: ')+description)
            for row in self.doc_pins.for_map(self.m['id']):
                p=xy(row['pos']);r=7;item=sc.addEllipse(p.x()-r,p.y()-r,r*2,r*2,QPen(QColor('#eeeeee'),1),QBrush(QColor('#b39cff')))
                item.setData(0,'document');item.setData(1,row['id']);item.setZValue(10);item.setToolTip(('Personal pin: ' if english() else 'Личная точка: ')+row['label'])
        for n,(typ,q) in enumerate(self.route):
            p=xy(q['pos']);t=sc.addSimpleText(str(n+1),QFont('Segoe UI',10,QFont.Bold));t.setBrush(QBrush(QColor('#fff')));t.setPos(p.x()-t.boundingRect().width()/2,p.y()-25);t.setZValue(12)
        sc.setSceneRect(QRectF(-25,-25,W+50,H+50).united(sc.itemsBoundingRect().adjusted(-10,-10,10,10)))
        if fit:self.view.fit_map()
    def showEvent(self,e):
        super().showEvent(e);self.view.fit_map()
