"""Lightweight visual dependency view; opened on demand."""
from i18n import tr,english,quest_name,secondary_name,map_name,trader_name
from PySide6.QtCore import Qt,QPointF,QRectF,QPoint,Signal
from PySide6.QtGui import QColor,QPen,QBrush,QFont,QPainter,QPainterPath,QPolygonF
from PySide6.QtWidgets import *
from quest_graph import QuestGraph
from quest_model import STATUSES
from collections import defaultdict
from theme import brand_header,app_icon

COLORS={'new':'#8796ae','active':'#8de0c1','done':'#789bd0'}
class GraphView(QGraphicsView):
    chosen=Signal(str)
    def __init__(self):
        super().__init__();self.setScene(QGraphicsScene(self));self.setRenderHints(QPainter.Antialiasing|QPainter.TextAntialiasing);self.setDragMode(QGraphicsView.ScrollHandDrag);self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse);self.setBackgroundBrush(QColor('#111917'));self.down=None
    def wheelEvent(self,e):
        factor=1.18 if e.angleDelta().y()>0 else 1/1.18
        if .08<self.transform().m11()*factor<4:self.scale(factor,factor)
    def mousePressEvent(self,e):self.down=e.position();super().mousePressEvent(e)
    def mouseReleaseEvent(self,e):
        key=None
        if e.button()==Qt.LeftButton and self.down is not None and (self.down-e.position()).manhattanLength()<6:
            for item in self.items(e.position().toPoint()):
                if item.data(0):key=item.data(0);break
        self.down=None;super().mouseReleaseEvent(e)
        if key:self.chosen.emit(key)
    def fit_graph(self):
        if not self.scene().sceneRect().isEmpty():self.fitInView(self.scene().sceneRect(),Qt.KeepAspectRatio)

class QuestTreeDialog(QDialog):
    open_card=Signal(str) # optional jump to the catalog
    show_map=Signal(str,str)
    def __init__(self,store,parent=None,guides=None,maps=None,stash_provider=None,mini_cache=None):
        super().__init__(parent);self.setWindowTitle(tr('Дерево квестов'));self.setWindowIcon(app_icon());self.resize(1200,760);self.setMinimumSize(780,480)
        self.store=store;self.guides=guides;self.maps=maps;self.stash_provider=stash_provider;self.mini_cache=mini_cache;self.cards={};self.graph=QuestGraph(store.by_id);self.focus_id=None;self.selected_id=None;self.node_items={}
        root=QVBoxLayout(self);root.setContentsMargins(16,16,16,16);root.setSpacing(12);root.addWidget(brand_header(tr('Дерево квестов'),'TARKOV NAVIGATOR'));bar=QHBoxLayout();root.addLayout(bar)
        self.combo=QComboBox();self.combo.setEditable(True);self.combo.setInsertPolicy(QComboBox.NoInsert);self.combo.setMaxVisibleItems(12)
        for key,q in sorted(store.by_id.items(),key=lambda x:x[1]['ru'].casefold()):self.combo.addItem(quest_name(q)+' / '+secondary_name(q),key)
        self.combo.completer().setFilterMode(Qt.MatchContains);self.combo.completer().setCaseSensitivity(Qt.CaseInsensitive)
        bar.addWidget(QLabel(tr('Квест в центре')));bar.addWidget(self.combo,1)
        self.center_btn=QPushButton(tr('Показать цепочку'));bar.addWidget(self.center_btn);self.card_menu_btn=QPushButton(tr('Карточки (0)'));self.card_menu=QMenu(self.card_menu_btn);self.card_menu_btn.setMenu(self.card_menu);self.card_menu.aboutToShow.connect(self.rebuild_card_menu);bar.addWidget(self.card_menu_btn);self.center_btn.clicked.connect(self.focus_combo);self.combo.activated.connect(lambda _:self.focus_combo());self.combo.lineEdit().returnPressed.connect(self.focus_combo)
        self.summary=QLabel();self.summary.setWordWrap(True);root.addWidget(self.summary)
        self.view=GraphView();root.addWidget(self.view,1);self.view.chosen.connect(self.node_clicked)
        bottom=QHBoxLayout();root.addLayout(bottom)
        self.details=QLabel();self.details.setWordWrap(True);bottom.addWidget(self.details,1)
        self.refocus=QPushButton(tr('В центр'));self.refocus.clicked.connect(lambda:self.set_focus(self.selected_id));bottom.addWidget(self.refocus)
        self.open_btn=QPushButton(tr('Открыть карточку'));self.open_btn.setObjectName('primary');self.open_btn.clicked.connect(self.open_selected);bottom.addWidget(self.open_btn)
        fit=QPushButton(tr('Вся цепочка'));fit.clicked.connect(self.view.fit_graph);bottom.addWidget(fit)
        legend=QLabel(tr('Щелчок по узлу — карточка. Колесо — масштаб, перетаскивание — панорама. Слева — предшествующие, справа — последующие. Серый — не начато, зелёный — активно, синий — выполнено.'));legend.setWordWrap(True);root.addWidget(legend)
        store.changed.connect(self.status_changed)
    def focus_combo(self):
        text=self.combo.currentText().strip();idx=self.combo.findText(text,Qt.MatchFixedString)
        if idx<0:
            candidates=[i for i in range(self.combo.count()) if text.casefold() in self.combo.itemText(i).casefold()]
            if len(candidates)==1:idx=candidates[0]
        if idx<0:self.summary.setText(tr('Выбери одно задание из результатов поиска.'));return
        self.set_focus(self.combo.itemData(idx))
    def set_focus(self,key):
        if key not in self.store.by_id:return
        self.focus_id=key;self.combo.blockSignals(True);self.combo.setCurrentIndex(self.combo.findData(key));self.combo.blockSignals(False)
        self.draw_graph();self.select_node(key);self.center_focus()
    def center_focus(self):
        self.view.fit_graph()
        if self.view.transform().m11()>1.35:
            self.view.resetTransform();self.view.scale(1.35,1.35);self.view.centerOn(self.node_items[self.focus_id])
        if self.view.transform().m11()<.68 and self.focus_id in self.node_items:
            self.view.resetTransform();self.view.scale(.8,.8);self.view.centerOn(self.node_items[self.focus_id])
    def showEvent(self,event):
        super().showEvent(event);self.center_focus()
    def draw_graph(self):
        levels,edges=self.graph.focus(self.focus_id);sc=self.view.scene();sc.clear();self.node_items={}
        columns=defaultdict(list)
        for key,level in levels.items():columns[level].append(key)
        coords={};w,h=232,88;gapx,gapy=76,24
        for level,keys in columns.items():
            keys.sort(key=lambda k:(self.store.by_id[k]['trader'],self.store.by_id[k]['ru'].casefold()))
            for i,key in enumerate(keys):coords[key]=QPointF(level*(w+gapx), (i-(len(keys)-1)/2)*(h+gapy))
        for a,b in edges:
            p=coords[a]+QPointF(w,h/2);q=coords[b]+QPointF(0,h/2)
            path=QPainterPath(p);mid=(p.x()+q.x())/2;path.cubicTo(QPointF(mid,p.y()),QPointF(mid,q.y()),q)
            pen=QPen(QColor('#5c776a'),2);sc.addPath(path,pen)
            sc.addPolygon(QPolygonF([q,QPointF(q.x()-8,q.y()-5),QPointF(q.x()-8,q.y()+5)]),QPen(Qt.NoPen),QBrush(QColor('#5c776a')))
        for key,p in coords.items():
            q=self.store.by_id[key];color=QColor(COLORS[self.store.status(key)])
            rect=sc.addRect(QRectF(p.x(),p.y(),w,h),QPen(color,3 if key==self.focus_id else 1.5),QBrush(QColor('#22302a')))
            rect.setData(0,key);self.node_items[key]=rect
            title=sc.addText(quest_name(q),QFont('Segoe UI',10,QFont.DemiBold));title.setDefaultTextColor(QColor('#e3e8e3'));title.setTextWidth(w-18);title.setPos(p.x()+7,p.y()+4);title.setData(0,key)
            status=sc.addSimpleText(trader_name(q['trader'])+' · '+tr(STATUSES[self.store.status(key)]),QFont('Segoe UI',8));status.setBrush(QBrush(color));status.setPos(p.x()+9,p.y()+h-23);status.setData(0,key)
            extra=[quest_name(self.store.by_id[r]) for r in self.graph.parents[key] if r not in coords]
            tip=quest_name(q)+' / '+secondary_name(q)+ (tr('\nДругие предшествующие: ')+', '.join(extra) if extra else '')
            for item in (rect,title,status):item.setToolTip(tip)
        sc.setSceneRect(sc.itemsBoundingRect().adjusted(-30,-30,30,30))
        before=sum(n<0 for n in levels.values());after=sum(n>0 for n in levels.values())
        self.summary.setText(tr(f'{quest_name(self.store.by_id[self.focus_id])} · предшествующие: {before}, последующие: {after}. Только известные связи из базы; другие требования проверяй в карточке.'))
    def select_node(self,key):
        if key not in self.store.by_id:return
        self.selected_id=key
        for k,r in self.node_items.items():r.setPen(QPen(QColor('#e5b775' if k==key else COLORS[self.store.status(k)]),3 if k==key else 1.5))
        q=self.store.by_id[key];missing=self.graph.unresolved(key,self.store.status)
        names=[quest_name(self.store.by_id[r]) if r in self.store.by_id else tr('Неизвестный квест') for r in missing]
        self.details.setText(quest_name(q)+' · '+tr(STATUSES[self.store.status(key)])+(tr('\nНе завершены предшествующие: ')+', '.join(names) if names else tr('\nНет незавершённых известных предшествующих. Это не гарантия доступности.')))
        self.refocus.setEnabled(key!=self.focus_id)
    def open_selected(self):
        if self.selected_id:self.open_popup(self.selected_id)
    def node_clicked(self,key):
        self.select_node(key);self.open_popup(key)
    def open_popup(self,key):
        if key not in self.store.by_id:return
        if key in self.cards:
            card=self.cards[key]
        else:
            from quest_card_ui import QuestCardDialog
            if self.guides is None:
                from guide_model import GuideStore
                self.guides=GuideStore(self.store.mode)
            if self.maps is None:
                from catalog_data import maps_for
                self.maps={m['id']:m for m in maps_for(self.store.mode)['maps']}
            if self.mini_cache is None:self.mini_cache={}
            card=QuestCardDialog(key,self.store,self.guides,self.maps,self.stash_provider,self,self.mini_cache)
            character=self.property('characterName')
            if character:card.setWindowTitle(card.windowTitle()+' · '+character)
            owner=self.parent()
            if owner and hasattr(owner,'prefs'):card.apply_window_preferences(owner.prefs)
            self.cards[key]=card
            card.show_map.connect(self.show_map);card.show_catalog.connect(self.open_card)
            card.dismissed.connect(lambda k,c=card:self.drop_card(k,c))
            # Cascade on the right, within the current monitor. Pin only when explicitly selected.
            screen=self.screen().availableGeometry()
            card.resize(min(card.width(),screen.width()),min(card.height(),screen.height()))
            offset=((len(self.cards)-1)%7)*30
            x=max(screen.left(),min(self.geometry().right()-card.width()-24-offset,screen.right()-card.width()))
            y=max(screen.top(),min(self.geometry().top()+64+offset,screen.bottom()-card.height()))
            card.move(x,y);self.update_card_count()
        if card.isMinimized():card.showNormal()
        else:card.show()
        card.raise_();card.activateWindow()
        return card
    def drop_card(self,key,card):
        if self.cards.get(key) is card:self.cards.pop(key);self.update_card_count()
    def update_card_count(self):
        self.card_menu_btn.setText(tr(f'Карточки ({len(self.cards)})'))
    def rebuild_card_menu(self):
        self.card_menu.clear()
        if not self.cards:
            self.card_menu.addAction(tr('Нет открытых карточек')).setEnabled(False);return
        for key,card in self.cards.items():
            suffix=tr(' (скрыто)') if not card.isVisible() or card.isMinimized() else ''
            self.card_menu.addAction(quest_name(self.store.by_id[key])+suffix,lambda _checked=False,k=key:self.open_popup(k))
        self.card_menu.addSeparator()
        self.card_menu.addAction(tr('Скрыть все'),self.hide_cards)
        self.card_menu.addAction(tr('Закрыть все'),self.close_cards)
    def hide_cards(self):
        for card in list(self.cards.values()):card.hide()
    def close_cards(self):
        for card in list(self.cards.values()):card.close()
    def refresh_cards(self):
        for card in list(self.cards.values()):card.refresh_guide()
    def done(self,result):
        self.close_cards();super().done(result)
    def closeEvent(self,event):
        self.close_cards();super().closeEvent(event)
    def status_changed(self,_):
        if self.focus_id:self.draw_graph();self.select_node(self.selected_id or self.focus_id)
