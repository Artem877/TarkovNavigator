"""Navigator's static Qt theme. No animation, filters or runtime image generation."""
from pathlib import Path
from PySide6.QtGui import QIcon,QPixmap,QPalette,QColor
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel,QHBoxLayout,QVBoxLayout,QWidget
ASSETS=Path(__file__).resolve().parent/'assets'
ACCENT='#e5b775'
def app_icon(): return QIcon(str(ASSETS/'navigator.ico'))
def brand_header(title,subtitle=None):
    """Single compact, reusable header for the four screens."""
    widget=QWidget();widget.setObjectName('brandHeader')
    row=QHBoxLayout(widget);row.setContentsMargins(0,0,0,0);row.setSpacing(11)
    mark=QLabel();mark.setFixedSize(44,44)
    mark.setPixmap(QPixmap(str(ASSETS/'navigator.png')).scaled(44,44,Qt.KeepAspectRatio,Qt.SmoothTransformation));row.addWidget(mark)
    text=QVBoxLayout();text.setSpacing(1)
    if subtitle:
        name=QLabel(subtitle);name.setObjectName('brandName');text.addWidget(name)
    heading=QLabel(title);heading.setObjectName('heading');text.addWidget(heading)
    row.addLayout(text);row.addStretch()
    return widget
def palette():
    p=QPalette()
    for role,color in [('Window','#151b1b'),('WindowText','#e3e8e3'),('Base','#111817'),('AlternateBase','#1c2523'),('Text','#e3e8e3'),('Button','#25312e'),('ButtonText','#e3e8e3'),('Highlight','#38574e'),('HighlightedText','#ffffff'),('ToolTipBase','#26332f'),('ToolTipText','#e3e8e3'),('Link','#e5b775'),('PlaceholderText','#93a49c')]:
        p.setColor(getattr(QPalette,role),QColor(color))
    return p
STYLE="""
QWidget { color:#e3e8e3; font-family:'Segoe UI','DejaVu Sans'; font-size:13px; }
QMainWindow,QDialog { background:#151b1b; }
QLabel { background:transparent; }
QLabel#heading {font-size:21px;font-weight:700;color:#edf1eb;}
QLabel#brandName {font-size:11px;font-weight:700;color:#e5b775;}
QLabel#section {font-size:12px;font-weight:700;color:#e5b775;}
QLabel#muted {color:#a5b5ad;}
QLabel#metric {font-size:13px;font-weight:600;color:#b5c8bb;}
QFrame#panel {background:#1b2422;border:1px solid #35443e;border-radius:10px;}
QFrame#divider {color:#35443e;}
QPushButton {background:#25312e;border:1px solid #405249;border-radius:6px;padding:7px 12px;}
QPushButton:hover {background:#30433a;border-color:#789788;}
QPushButton:pressed {background:#172a23;}
QPushButton:focus {border-color:#e5b775;}
QPushButton:disabled {color:#82918b;background:#202927;border-color:#303d36;}
QPushButton#primary {background:#e5b775;border-color:#e5b775;color:#182321;font-weight:700;}
QPushButton#primary:hover {background:#f4cf97;}
QPushButton#primary:pressed {background:#c99c5c;}
QPushButton#primary:disabled {background:#3a3930;border-color:#48483b;color:#9e9d8e;}
QLineEdit,QSpinBox,QComboBox,QTextEdit,QPlainTextEdit,QTextBrowser {background:#111817;border:1px solid #384941;border-radius:6px;padding:6px;selection-background-color:#38574e;}
QLineEdit:focus,QComboBox:focus,QTextEdit:focus,QPlainTextEdit:focus {border-color:#e5b775;}
QComboBox {padding-right:25px;}
QComboBox::drop-down {width:24px;border:0;}
QComboBox::down-arrow {image:url(@CHEVRON@);width:16px;height:16px;}
QComboBox QAbstractItemView {background:#202b27;border:1px solid #405249;selection-background-color:#38574e;outline:0;}
QTreeWidget,QTableView,QTableWidget,QListWidget {background:#19221f;border:1px solid #35443e;border-radius:7px;alternate-background-color:#202b27;outline:none;gridline-color:#28352e;selection-background-color:#35564a;selection-color:#f8faf6;}
QTreeWidget::item,QListWidget::item {padding:5px;}
QTreeWidget::item:selected,QListWidget::item:selected,QTableView::item:selected {background:#35564a;color:#fff;}
QHeaderView::section {background:#25332d;color:#c0d0c4;padding:8px 7px;border:0;border-bottom:1px solid #405249;font-weight:600;}
QTableCornerButton::section {background:#25332d;border:0;}
QTabWidget::pane {border:1px solid #35443e;border-radius:7px;top:-1px;}
QTabBar::tab {background:#202b27;padding:10px 15px;color:#b6c4bc;border-bottom:2px solid transparent;}
QTabBar::tab:selected {background:#25332d;border-bottom:2px solid #e5b775;color:#f1d2a4;}
QTabBar::tab:hover {background:#30433a;}
QCheckBox {spacing:7px;}
QCheckBox::indicator,QTreeWidget::indicator,QListWidget::indicator {width:15px;height:15px;border:1px solid #637b70;border-radius:3px;background:#111817;}
QCheckBox::indicator:checked,QTreeWidget::indicator:checked,QListWidget::indicator:checked {background:#e5b775;border-color:#e5b775;image:url(@CHECK@);}
QCheckBox::indicator:disabled {background:#25312e;border-color:#384941;}
QSplitter::handle {background:#151b1b;}
QSplitter::handle:hover {background:#587567;}
QScrollArea {border:0;background:transparent;}
QScrollBar:vertical {background:#151b1b;width:12px;margin:2px;}
QScrollBar:horizontal {background:#151b1b;height:12px;margin:2px;}
QScrollBar::handle {background:#465b50;border-radius:4px;min-height:26px;min-width:26px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
QMenuBar,QMenu {background:#1b2422;}
QMenuBar::item {padding:6px 12px;}
QMenuBar::item:selected,QMenu::item:selected {background:#38574e;}
QMenu::item {padding:7px 20px;}
QStatusBar {background:#1b2422;color:#a6b8ad;}
QStatusBar::item {border:0;}
QToolTip {color:#edf1eb;background:#26332f;border:1px solid #637b70;}
QGraphicsView {border:1px solid #35443e;border-radius:7px;}
""".replace('@CHEVRON@',(ASSETS/'chevron.png').as_posix()).replace('@CHECK@',(ASSETS/'check.png').as_posix())

def scaled_style(percent):
    """Scale widget text / padding, not the map coordinate geometry."""
    import re
    return re.sub(r'(\d+)px',lambda m:str(max(1,round(int(m.group(1))*percent/100)))+'px',STYLE)
