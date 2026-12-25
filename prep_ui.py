from i18n import tr,english,quest_name,secondary_name,map_name,trader_name
from PySide6.QtCore import Qt
from PySide6.QtWidgets import *
from guide_model import item_locations
from prep_model import quantity,fingerprint
import html
from prep_display import item_condition,compact_items
from theme import brand_header,app_icon

class PreparationDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent);self.setWindowTitle(tr('Подготовка к рейду'));self.setWindowIcon(app_icon());self.resize(1150,680);self.setMinimumSize(780,480)
        self.data=None;self.packed=set();self.context=None;self.row_map={}
        root=QVBoxLayout(self);root.setContentsMargins(16,16,16,16);root.setSpacing(12);root.addWidget(brand_header(tr('Подготовка к рейду'),'TARKOV NAVIGATOR'));self.summary=QLabel();self.summary.setObjectName('section');root.addWidget(self.summary)
        self.scope=QLabel();self.scope.setWordWrap(True);root.addWidget(self.scope)
        self.tabs=QTabWidget();root.addWidget(self.tabs,1)
        page=QWidget();layout=QVBoxLayout(page);self.tree=QTreeWidget();self.tree.setHeaderLabels([tr('Готово / группа'),tr('Предмет'),tr('Кол-во'),tr('Для заданий'),tr('В снимке схрона')]);self.tree.setAlternatingRowColors(True);self.tree.setRootIsDecorated(True);layout.addWidget(self.tree,1)
        h=self.tree.header();h.setSectionResizeMode(0,QHeaderView.ResizeToContents);h.setSectionResizeMode(1,QHeaderView.Stretch);h.setSectionResizeMode(2,QHeaderView.ResizeToContents);h.setSectionResizeMode(3,QHeaderView.Interactive);h.setSectionResizeMode(4,QHeaderView.Interactive);self.tree.setColumnWidth(3,215);self.tree.setColumnWidth(4,200)
        self.details=QPlainTextEdit();self.details.setReadOnly(True);self.details.setMaximumHeight(140);self.details.setPlaceholderText(tr('Выбери предмет, чтобы увидеть варианты и ориентиры задания.'));layout.addWidget(self.details)
        self.tabs.addTab(page,tr('Что взять в рейд'))
        self.reference=QTextBrowser();self.reference.setOpenExternalLinks(False);self.tabs.addTab(self.reference,tr('Найти / сдать отдельно'))
        self.tasks=QTextBrowser();self.tabs.addTab(self.tasks,tr('Выбранные квесты'))
        bottom=QHBoxLayout();root.addLayout(bottom);self.counter=QLabel();self.counter.setObjectName('metric');bottom.addWidget(self.counter,1)
        copy=QPushButton(tr('Копировать список'));copy.clicked.connect(self.copy_list);bottom.addWidget(copy)
        reset=QPushButton(tr('Сбросить отметки'));reset.clicked.connect(self.reset_marks);bottom.addWidget(reset)
        close=QPushButton(tr('Закрыть'));close.clicked.connect(self.close);bottom.addWidget(close)
        self.tree.currentItemChanged.connect(self.detail);self.tree.itemChanged.connect(self.changed)
    def update_plan(self,data,project=None,context=None):
        self.data=data
        if context!=self.context:self.packed.clear();self.context=context
        valid={fingerprint(r) for r in data['rows']};self.packed.intersection_update(valid)
        self.summary.setText(tr(f'{data["map"]} · {len(data["tasks"])} квестов · {data["goals"]} отмеченных целей'))
        self.scope.setText(tr('Количество на выбранные квесты целиком, не остаток целей. *Ключ — проверь нужную дверь.'))
        self.tree.blockSignals(True);self.tree.setColumnHidden(4,project is None);self.tree.clear();self.row_map={};groups={}
        for i,r in enumerate(data['rows']):
            if r['group'] not in groups:
                group=QTreeWidgetItem(self.tree,[tr(r['group'])]);group.setFirstColumnSpanned(True);groups[r['group']]=group;group.setExpanded(True)
            titles=[data['titles'][k] for k in r['sources']]
            found=item_locations(project,r['items']) if project is not None and r['kind']!='Проверить квестовый инвентарь' else []
            location=tr('Квестовый инвентарь') if r['kind']=='Проверить квестовый инвентарь' else ('; '.join(dict.fromkeys(x[1] for x in found)) if found else tr('Нет совпадения')) if project is not None else tr('Не подключён')
            flags=tr(' · карта не уточнена') if r['scope']=='unknown' else ''
            row=QTreeWidgetItem(groups[r['group']],['',tr(compact_items(r['items'])),tr(quantity(r)),', '.join(titles),location])
            row.setFlags(row.flags()|Qt.ItemIsUserCheckable);row.setCheckState(0,Qt.Checked if fingerprint(r) in self.packed else Qt.Unchecked);row.setData(0,Qt.UserRole,i)
            row.setToolTip(1,'\n'.join(r['items'])+flags);row.setToolTip(3,'\n'.join(titles));row.setToolTip(4,'\n'.join(x[0]+' — '+x[1] for x in found) if found else location)
            self.row_map[i]=r
        self.tree.blockSignals(False);self.details.clear();self.update_counter()
        e=lambda x:html.escape(tr(x))
        if data['after']:
            self.reference.setHtml(tr('<h3>Не клади эти вещи в рейд автоматически</h3>')+''.join('<p><b>'+e(data['titles'][r['task']])+'</b><br>'+e(r['kind'])+' · '+e(', '.join(r['items']))+(f' ×{r["count"]}' if r['count'] else '')+(tr(' · необязательно') if r['optional'] else '')+(tr(' · найдено в рейде') if 'найдено в рейде' in r['note'].casefold() else '')+'</p>' for r in data['after']))
        else:self.reference.setPlainText(tr('Отдельные требования по поиску и сдаче предметов не указаны.'))
        self.tasks.setHtml(tr('<h3>Выбранные квесты и ориентиры</h3>')+(''.join('<p>'+e(data['titles'][k])+('<br>'+e(', '.join(data['orientations'].get(k,[]))) if data['orientations'].get(k) else '')+(tr(' — особые предметы не указаны') if k in data['missing'] else '')+'</p>' for k in data['tasks']) or tr('<p>Отметь цели в списке или на карте.</p>'))+(tr(f'<p>Исключено требований, явно относящихся к другим картам: {data["excluded"]}.</p>') if data['excluded'] else ''))
        if not data['rows']:self.details.setPlainText(tr('Особые предметы в базе не указаны.') if data['tasks'] else tr('Отметь цели на карте.'))
    def changed(self,item,column):
        i=item.data(0,Qt.UserRole)
        if i is None or i not in self.row_map:return
        key=fingerprint(self.row_map[i])
        if item.checkState(0)==Qt.Checked:self.packed.add(key)
        else:self.packed.discard(key)
        self.update_counter()
    def update_counter(self):
        self.counter.setText(tr(f'Отмечено: {len(self.packed)} / {len(self.row_map)} строк · отметки ручные'))
    def detail(self,current,previous):
        i=current.data(0,Qt.UserRole) if current else None
        if i is None or i not in self.row_map:self.details.clear();return
        r=self.row_map[i]
        cond=item_condition(r['kind'],r['items'],r['optional'],any('найдено в рейде' in n.casefold() for n in r['notes']))
        lines=[f"• {tr(name)}" for name in r['items']]
        if r.get('group_counts'):lines.append(tr('Количество по условию: ')+', '.join(map(str,r['group_counts'])))
        if cond:lines.append(tr(cond))
        for k in r['sources']:
            places=self.data['orientations'].get(k,[])
            if places:lines.append(tr('Ориентиры задания: ')+self.data['titles'][k]+' — '+', '.join(places))
        self.details.setPlainText('\n'.join(lines))
    def reset_marks(self):
        self.packed.clear()
        for i in range(self.tree.topLevelItemCount()):
            group=self.tree.topLevelItem(i)
            for j in range(group.childCount()):group.child(j).setCheckState(0,Qt.Unchecked)
        self.update_counter()
    def copy_list(self):
        if not self.data:return
        lines=[self.summary.text(),self.scope.text()]
        for r in self.data['rows']:
            lines.append(('✓ ' if fingerprint(r) in self.packed else '□ ')+tr(', '.join(r['items']))+' · '+tr(quantity(r))+' · '+', '.join(self.data['titles'][k] for k in r['sources'])+(tr(' · варианты / комплект — уточнить') if len(r['items'])>1 else ''))
        for k,places in self.data['orientations'].items():
            if places:lines.append(self.data['titles'][k]+' — '+', '.join(places))
        QApplication.clipboard().setText('\n'.join(lines))
