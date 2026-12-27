"""Independent local UNTAR character; only the seasonal quest facts are shared."""
from pathlib import Path

NAME = 'UNTAR Control'
MODE = 'pvp-season'
QUEST_FILE = 'quest_status_untar-control.json'
RAID_FILE = 'raid_progress_untar-control.json'

# Original blue/white field-service visual treatment; no official game insignia.
STYLE = '''
QWidget#untarPage,QMainWindow,QDialog {background:#142333;}
QFrame#untarNotice {background:#1b344c;border:1px solid #416b93;border-left:4px solid #82bbf0;border-radius:8px;}
QLabel#untarTitle {color:#b9e1ff;font-weight:700;}
QLabel#untarHint {color:#d5e5f2;}
QLabel#brandName,QLabel#section {color:#94caff;}
QLabel#heading {color:#f0f7ff;}
QLabel#muted {color:#afc3d6;}
QLabel#metric {color:#bcd8ef;}
QFrame#panel {background:#192c40;border-color:#34546f;}
QPushButton {background:#25415a;border-color:#446888;color:#e5f0fa;}
QPushButton:hover {background:#315878;border-color:#7bb6e8;}
QPushButton:pressed {background:#1a3854;}
QPushButton:focus {border-color:#9dd6ff;}
QPushButton:disabled {background:#233344;color:#869aaf;border-color:#384b60;}
QPushButton#primary {background:#8ac6f8;border-color:#8ac6f8;color:#142c42;}
QPushButton#primary:hover {background:#b4ddff;}
QPushButton#primary:pressed {background:#6eaadc;}
QPushButton#primary:disabled {background:#283d51;border-color:#45617b;color:#97aec2;}
QLineEdit,QComboBox,QTextBrowser {background:#142333;border-color:#385773;selection-background-color:#376b96;}
QLineEdit:focus,QComboBox:focus {border-color:#8ac6f8;}
QComboBox QAbstractItemView {background:#1c3147;border-color:#446888;selection-background-color:#376b96;}
QTableView,QTreeWidget,QTableWidget,QListWidget {background:#192b3e;alternate-background-color:#20374c;border-color:#36536c;selection-background-color:#376b96;}
QTableView::item:selected,QTreeWidget::item:selected,QListWidget::item:selected {background:#376b96;color:#fff;}
QHeaderView::section,QTableCornerButton::section {background:#263f57;color:#ccdef0;border-bottom-color:#446888;}
QSplitter::handle {background:#142333;}
QSplitter::handle:hover {background:#426c94;}
QScrollBar::handle {background:#476c8e;}
'''

def quest_path(profile):
    return Path(profile)/QUEST_FILE

def raid_path(profile):
    return Path(profile)/RAID_FILE

def create_page(store, parent, stash_provider):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QFrame,QLabel,QPushButton
    from i18n import english
    from quest_ui import QuestPage
    en=english()
    root=QWidget(parent);root.setObjectName('untarPage');root.setStyleSheet(STYLE)
    outer=QVBoxLayout(root);outer.setContentsMargins(10,9,10,5);outer.setSpacing(3)
    notice=QFrame();notice.setObjectName('untarNotice');row=QHBoxLayout(notice);row.setContentsMargins(12,9,12,9)
    words=QVBoxLayout();words.setSpacing(4)
    title=QLabel('SEPARATE CHARACTER · START FROM ZERO' if en else 'ОТДЕЛЬНЫЙ ПЕРСОНАЖ · ПРОГРЕСС С НУЛЯ');title.setObjectName('untarTitle');words.addWidget(title)
    hint=QLabel('Import or mark quests for UNTAR separately. Quest links can differ from your main character; nothing is copied from its progress.' if en else 'Добавляй и отмечай задания UNTAR отдельно. Цепочки могут отличаться от основного персонажа; его прогресс сюда не переносится.');hint.setWordWrap(True);hint.setObjectName('untarHint');words.addWidget(hint)
    date=store.data.get('snapshot','')
    data=QLabel((f'Seasonal catalogue snapshot: {date}. Current UNTAR-specific quests and conditions may be missing.' if en else f'Снимок сезонного каталога: {date}. Новые задания и условия UNTAR могут отсутствовать.'));data.setObjectName('muted');data.setWordWrap(True);words.addWidget(data)
    row.addLayout(words,1)
    start=QPushButton('Early quests' if en else 'Начальные задания');start.setToolTip('Show known low levels first, then quests without level data. Not the actual unlock order.' if en else 'Сначала известные низкие уровни, затем задания без указанного уровня. Это не порядок разблокировки.');row.addWidget(start,0,Qt.AlignVCenter)
    outer.addWidget(notice)
    page=QuestPage(store,root,stash_provider,title='UNTAR quests' if en else 'Задания UNTAR',subtitle=NAME.upper(),known_levels_first=True)
    def by_level():
        page.reset_filters();page.table.sortByColumn(2,Qt.AscendingOrder)
        if page.proxy.rowCount():page.table.selectRow(0);page.table.scrollToTop()
    start.clicked.connect(by_level);by_level();outer.addWidget(page,1)
    return root,page
