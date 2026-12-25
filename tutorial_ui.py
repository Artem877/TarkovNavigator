"""Offline, replayable first-run guide. It never writes quest or raid progress."""
from pathlib import Path
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPixmap,QPainter,QColor,QPen
from PySide6.QtWidgets import (QDialog,QWidget,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
    QFrame,QScrollArea,QProgressBar,QSizePolicy)
from i18n import english
from theme import brand_header,app_icon

SCREENSHOTS=Path(__file__).resolve().parent/'docs'/'screenshots'

# (title, intro, instructions, tip, screenshot) in the two interface languages.
STEPS=(
 (('Добро пожаловать!', 'Начни с заданий, затем подготовь маршрут и всё необходимое для рейда.',
   ('Импортируй свои активные задания или добавь их вручную.',
    'Выбери цели на карте и построй приблизительный план.',
    'Проверь список предметов перед рейдом.'),
   'Обучение не изменяет твой игровой прогресс. Его можно пройти заново из меню «Настройки».'),
  ('Welcome!', 'Start with your quests, then plan the route and prepare for the raid.',
   ('Import active quests or add them manually.',
    'Select map objectives and build an approximate plan.',
    'Check the items to bring before entering the raid.'),
   'The tutorial does not change your progress. You can reopen it from Settings.'),'quests.png'),
 (('Импорт заданий со скриншотов', 'Самый быстрый способ перенести список активных квестов.',
   ('В игре открой общий список активных заданий. Сделай снимки видимых строк; при необходимости прокрути список.',
    'В Navigator нажми «Импорт заданий», выбери снимки и язык OCR. Можно также вставить названия, по одному на строку.',
    'Нажми «Найти задания». Проверь совпадения и вкладку «Выполненные по цепочкам». Затем нажми «Сохранить отмеченные».'),
   'Например, при импорте четвёртой части цепочки предыдущие части могут быть предложены как выполненные. Проверь отметки до сохранения. OCR работает локально на Windows.'),
  ('Import quests from screenshots', 'The fastest way to transfer your active quest list.',
   ('Open the active quest list in-game. Capture the visible rows; scroll if needed.',
    'In Navigator, select Import quests, choose the images and OCR language. You can also paste one quest title per line.',
    'Select Match quests. Review matches and Completed prerequisites, then Save selected.'),
   'For example, importing part four may suggest earlier chain parts as completed. Review the selections before saving. OCR runs locally on Windows.'),'import.png'),
 (('Добавление и статусы вручную', 'Необязательно импортировать весь список.',
   ('В «Мои задания» введи название квеста на русском или английском.',
    'Выбери строку и нажми «Активное». После завершения в игре отметь «Выполнено».',
    'Используй фильтры по статусу, торговцу и локации.'),
   'Если квест не найден, проверь написание — текущая база может быть неполной.'),
  ('Add quests and change statuses', 'You do not have to import the whole list.',
   ('In My quests, type a quest title in Russian or English.',
    'Select the quest and choose Active. After completing it in the game, choose Completed.',
    'Filter by status, trader or location.'),
   'If a quest is missing, check the spelling. The current catalog may be incomplete.'),'quests.png'),
 (('Карточка задания', 'Узнай, что предстоит сделать и взять с собой.',
   ('Выбери задание в каталоге. Справа появятся условия, предметы и доступные ориентиры.',
    'Если есть координаты, выбери локацию и посмотри мини-карту.',
    'Нажми «Показать на полной карте», чтобы перейти к планированию.'),
   'При отсутствии точных данных воспользуйся ссылкой на подробное описание.'),
  ('Quest details', 'See what to do and what to bring.',
   ('Select a quest in the catalog. Requirements, items and available landmarks appear on the right.',
    'If coordinates are available, select a location and view the mini-map.',
    'Choose Show on full map to continue planning.'),
   'Use the detailed guide link if exact information is missing.'),'quests.png'),
 (('Карта и маршрут', 'Выбирай только те цели, которые собираешься выполнить.',
   ('Открой «Карты и рейды», выбери локацию и сторону. Выбери известный район появления из списка или на карте.',
    'Выбери выход и подтверди его доступность для текущего рейда.',
    'Отметь нужные квестовые цели в списке или на карте. Нажми «Построить план маршрута».'),
   'Цели по умолчанию не выбраны. Маршрут приблизительный: он не учитывает все препятствия и ситуацию в игре.'),
  ('Maps and route planning', 'Select only the objectives you want to complete.',
   ('Open Maps and raids, choose a location and faction. Select a known spawn area from the list or on the map.',
    'Choose an extract and confirm that it is available for this raid.',
    'Check the required objectives in the list or on the map. Select Build route plan.'),
   'Objectives are unchecked by default. Routes are approximate and do not account for every obstacle or live game condition.'),'maps.png'),
 (('Подготовка к рейду', 'Не нужно выбирать одни и те же квесты дважды.',
   ('После выбора целей на карте нажми «Подготовка к рейду».',
    'Проверь ключи, маркеры и другие предметы, предложенные для выбранных заданий.',
    'Отмечай собранное вручную; при необходимости скопируй список.'),
   'Если особые предметы не указаны, проверь условия задания: не все требования есть в базе.'),
  ('Raid preparation', 'No need to select the same quests twice.',
   ('After choosing map objectives, select Raid preparation.',
    'Review the keys, markers and other suggested items for the selected quests.',
    'Check off packed items manually; copy the list if needed.'),
   'If no required items are listed, check the quest requirements. The catalog is not complete.'),'preparation.png'),
 (('Дерево квестов и карточки', 'Проверь, какие задания открывают следующие части.',
   ('Нажми «Дерево квестов» в каталоге или в окне карты.',
    'Найди нужное задание и посмотри его предшественников и продолжения.',
    'Выбери узел и открой карточку. Можно открыть несколько окон, закрепить или закрыть их.'),
   'Дерево отображает известные связи, а не гарантирует выполнение всех условий открытия.'),
  ('Quest tree and cards', 'See which quests unlock the next parts.',
   ('Open Quest tree from the catalog or map window.',
    'Find a quest and inspect its prerequisites and next steps.',
    'Select a node and open its card. Multiple cards can be opened, pinned or closed.'),
   'The tree shows known dependencies, not every requirement for unlocking quests.'),'tree.png'),
 (('Всё готово к первому рейду', 'Теперь можно пользоваться приложением в своём темпе.',
   ('При желании настрой язык, масштаб, трей и горячие клавиши в «Настройки».',
    'Сохраняй резервную копию прогресса через вкладку «Данные».',
    'Чтобы вернуться к этим шагам, выбери «Настройки → Обучение» или кнопку в общих настройках.'),
   'Navigator — отдельный справочник. Он не подключается к процессу игры и не автоматизирует игровые действия.'),
  ('Ready for your first raid', 'Use Navigator at your own pace.',
   ('Adjust language, scale, tray and shortcuts in Settings if you wish.',
    'Back up your progress from the Data tab.',
    'To revisit these steps, choose Settings → Tutorial or the button in General settings.'),
   'Navigator is a standalone reference. It does not access the game process or automate in-game actions.'),'maps.png'),
)

def l(ru,en): return en if english() else ru

def label(text='',name=None):
    item=QLabel(text);item.setWordWrap(True)
    if name:item.setObjectName(name)
    return item

class ScreenshotView(QWidget):
    """Fit the real screenshot into its own frame, never stretch or crop the UI."""
    def __init__(self,parent=None):
        super().__init__(parent);self.pixmap=QPixmap()
        self.setMinimumSize(160,150);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
    def load(self,name):
        self.pixmap=QPixmap(str(SCREENSHOTS/name));self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.SmoothPixmapTransform)
        area=QRectF(self.rect()).adjusted(7,7,-7,-7)
        p.setPen(QPen(QColor('#405249'),1));p.setBrush(QColor('#111817'))
        p.drawRoundedRect(area,7,7)
        if self.pixmap.isNull():
            p.setPen(QColor('#a5b5ad'));p.drawText(area,Qt.AlignCenter,l('Иллюстрация недоступна','Illustration unavailable'));return
        area=area.adjusted(6,6,-6,-6)
        ratio=min(area.width()/self.pixmap.width(),area.height()/self.pixmap.height())
        w=self.pixmap.width()*ratio;h=self.pixmap.height()*ratio
        target=QRectF(area.center().x()-w/2,area.center().y()-h/2,w,h)
        p.drawPixmap(target,self.pixmap,QRectF(self.pixmap.rect()))

class TutorialDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent);self.index=0;self.completed=False
        self.setWindowTitle(l('Обучение · Tarkov Navigator','Tutorial · Tarkov Navigator'));self.setWindowIcon(app_icon())
        self.setModal(True);self.resize(1080,670);self.setMinimumSize(600,460)
        root=QVBoxLayout(self);root.setContentsMargins(18,16,18,16);root.setSpacing(12)
        top=QHBoxLayout();top.addWidget(brand_header(l('Первый рейд','First raid'),'TARKOV NAVIGATOR'),1)
        self.counter=label('','metric');top.addWidget(self.counter);root.addLayout(top)
        self.progress=QProgressBar();self.progress.setRange(0,len(STEPS));self.progress.setTextVisible(False);self.progress.setFixedHeight(6)
        self.progress.setStyleSheet('QProgressBar{border:0;border-radius:3px;background:#29352f;} QProgressBar::chunk{background:#e5b775;border-radius:3px;}')
        root.addWidget(self.progress)
        self.title=label('','heading');root.addWidget(self.title)
        self.intro=label('','muted');root.addWidget(self.intro)
        content=QHBoxLayout();content.setSpacing(14);root.addLayout(content,1)
        panel=QFrame();panel.setObjectName('panel');panel_layout=QVBoxLayout(panel);panel_layout.setContentsMargins(14,12,14,12)
        self.instructions=[]
        for i in range(3):
            row=QHBoxLayout();row.setSpacing(10);n=label(str(i+1),'section');n.setAlignment(Qt.AlignTop);row.addWidget(n)
            item=label();item.setAlignment(Qt.AlignLeft|Qt.AlignTop);row.addWidget(item,1);panel_layout.addLayout(row)
            self.instructions.append(item)
        panel_layout.addStretch()
        self.tip=label('','muted');panel_layout.addWidget(self.tip)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(panel);scroll.setMinimumWidth(255);content.addWidget(scroll,44)
        preview=QVBoxLayout();self.image=ScreenshotView();preview.addWidget(self.image,1)
        self.image_caption=label(l('Пример интерфейса · без изменений твоих данных','Russian UI example · your data is unchanged'),'muted');preview.addWidget(self.image_caption)
        self.zoom=QPushButton(l('Увеличить снимок','Enlarge screenshot'));self.zoom.clicked.connect(self.enlarge);preview.addWidget(self.zoom)
        content.addLayout(preview,56)
        bottom=QHBoxLayout();self.skip=QPushButton(l('Пропустить','Skip'));self.skip.clicked.connect(self.reject);bottom.addWidget(self.skip)
        bottom.addStretch();self.back=QPushButton(l('Назад','Back'));self.back.clicked.connect(self.previous);bottom.addWidget(self.back)
        self.next=QPushButton();self.next.setObjectName('primary');self.next.clicked.connect(self.advance);self.next.setDefault(True);bottom.addWidget(self.next);root.addLayout(bottom)
        self.render_step()
    def render_step(self):
        ru,en,filename=STEPS[self.index];title,intro,items,tip=en if english() else ru
        self.title.setText(title);self.intro.setText(intro)
        for label_widget,text in zip(self.instructions,items):label_widget.setText(text)
        self.tip.setText(tip);self.image.load(filename)
        self.counter.setText(l(f'Шаг {self.index+1} из {len(STEPS)}',f'Step {self.index+1} of {len(STEPS)}'))
        self.progress.setValue(self.index+1);self.back.setEnabled(self.index>0)
        final=self.index==len(STEPS)-1
        self.next.setText(l('Начать работу','Start using Navigator') if final else l('Далее','Next'))
        self.skip.setVisible(True)
    def enlarge(self):
        if self.image.pixmap.isNull():return
        dialog=QDialog(self);dialog.setWindowTitle(l('Пример интерфейса','Interface example'));dialog.setWindowIcon(app_icon())
        layout=QVBoxLayout(dialog);view=ScreenshotView();view.pixmap=self.image.pixmap;layout.addWidget(view,1)
        close=QPushButton(l('Закрыть','Close'));close.clicked.connect(dialog.accept);layout.addWidget(close,0,Qt.AlignRight)
        available=self.screen().availableGeometry()
        dialog.resize(min(1320,available.width()-40),min(850,available.height()-40));dialog.exec()
    def previous(self):
        if self.index>0:self.index-=1;self.render_step()
    def advance(self):
        if self.index==len(STEPS)-1:self.completed=True;self.accept()
        else:self.index+=1;self.render_step()
