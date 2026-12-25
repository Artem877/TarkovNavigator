"""Local screenshot/text importer. OCR is opt-in and every change is previewed."""
import sys,tempfile
from pathlib import Path
from PySide6.QtCore import Qt,QProcess,QTimer
from PySide6.QtGui import QImageReader
from PySide6.QtWidgets import *
from quest_import import match_lines,completion_candidates
from i18n import english,quest_name,trader_name,tr
from theme import app_icon
def l(ru,en):return en if english() else ru
class ImportDialog(QDialog):
    def __init__(self,parent,store):
        super().__init__(parent);self.store=store;self.setWindowTitle(l('Импорт активных заданий','Import active quests'));self.setWindowIcon(app_icon());self.resize(960,740);self.completed=0;self.added=0;self._choices={};self._rebuilding=False;self._proposals={};self.temp=None;self.process=None;self.queue=[];self.errors=[];self.ocr_results=[]
        root=QVBoxLayout(self)
        hint=QLabel(l('Открой в игре общий список активных заданий. Сделай снимки видимой части списка (при необходимости прокрути), желательно обрезая до названий. Загрузи все сразу или вставь список названий, по одному на строку.','Open the active quest list in-game. Capture visible sections (scroll if needed), preferably crop to titles. Import all images at once or paste titles, one per line.'));hint.setWordWrap(True);root.addWidget(hint)
        row=QHBoxLayout();self.images=QPushButton(l('Загрузить скриншоты…','Load screenshots…'));self.images.clicked.connect(self.choose_images);row.addWidget(self.images)
        self.clip=QPushButton(l('Из буфера','From clipboard'));self.clip.clicked.connect(self.clip_image);row.addWidget(self.clip)
        self.ocr_lang=QComboBox();self.ocr_lang.addItem('Русский','ru-RU');self.ocr_lang.addItem('English','en-US');self.ocr_lang.setCurrentIndex(int(english()));row.addWidget(self.ocr_lang);row.addStretch();root.addLayout(row)
        self.text=QPlainTextEdit();self.text.setPlaceholderText(l('Вставьте названия заданий или результат OCR…','Paste quest titles or OCR text…'));self.text.setMaximumHeight(150);root.addWidget(self.text)
        self.info=QLabel(l('Подтверди активные задания и предполагаемые выполненные предыдущие части.','Confirm active quests and inferred completed prerequisites.'));self.info.setWordWrap(True);root.addWidget(self.info)
        row=QHBoxLayout();self.find=QPushButton(l('Найти задания','Match quests'));self.find.clicked.connect(self.preview);row.addWidget(self.find);row.addStretch();root.addLayout(row)
        self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels([l('Добавить','Add'),l('Строка','Input'),l('Задание / торговец','Quest / trader'),l('Результат','Result')]);self.table.setEditTriggers(QAbstractItemView.NoEditTriggers);self.table.setWordWrap(True);self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents);self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch);self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch);self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeToContents)
        self.tabs=QTabWidget();self.tabs.addTab(self.table,l('Активные задания','Active quests'));root.addWidget(self.tabs,1)
        completed_page=QWidget();c=QVBoxLayout(completed_page);c.setContentsMargins(6,6,6,6)
        c_hint=QLabel(l('Предыдущие части одной цепочки выбраны. Остальные связи требуют проверки: база не всегда говорит, что предыдущий квест должен быть именно завершён.','Earlier parts of a numbered chain are selected. Other links require review: the catalogue does not always specify that the prerequisite must be completed.'));c_hint.setWordWrap(True);c.addWidget(c_hint)
        self.complete_table=QTableWidget(0,4);self.complete_table.setHorizontalHeaderLabels([l('Выполнено','Done'),l('Квест','Quest'),l('На основании','Based on'),l('Причина','Reason')]);self.complete_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for i in (0,3):self.complete_table.horizontalHeader().setSectionResizeMode(i,QHeaderView.ResizeToContents)
        for i in (1,2):self.complete_table.horizontalHeader().setSectionResizeMode(i,QHeaderView.Stretch)
        self.complete_table.setWordWrap(True);c.addWidget(self.complete_table,1)
        actions=QHBoxLayout();self.select_all=QPushButton(l('Отметить все зависимости','Select all prerequisites'));self.select_all.clicked.connect(lambda:self.mark_completions(True));actions.addWidget(self.select_all);self.clear_all=QPushButton(l('Снять отметки','Clear selection'));self.clear_all.clicked.connect(lambda:self.mark_completions(False));actions.addWidget(self.clear_all);actions.addStretch();c.addLayout(actions)
        self.tabs.addTab(completed_page,l('Выполненные по цепочкам','Completed prerequisites'))
        self.infer=QCheckBox(l('Учитывать цепочки заданий','Include quest chains'));self.infer.setChecked(True);self.infer.toggled.connect(self.recompute);root.addWidget(self.infer)
        self.summary=QLabel('');self.summary.setWordWrap(True);root.addWidget(self.summary)
        self.table.itemChanged.connect(self.recompute);self.complete_table.itemChanged.connect(self.completion_changed)
        self.apply=QPushButton(l('Сохранить отмеченные','Save selected'));self.apply.setObjectName('primary');self.apply.setEnabled(False);self.apply.clicked.connect(self.commit)
        cancel=QPushButton(l('Отмена','Cancel'));cancel.clicked.connect(self.reject);r=QHBoxLayout();r.addStretch();r.addWidget(cancel);r.addWidget(self.apply);root.addLayout(r);self.text.textChanged.connect(self.invalidate)
        if sys.platform!='win32':self.clip.setEnabled(False);self.images.setEnabled(False);self.images.setToolTip(l('OCR работает на Windows 11; вставка текста доступна здесь.','OCR requires Windows 11; text import works here.'))
    def invalidate(self):
        self._rebuilding=True;self.table.setRowCount(0);self.complete_table.setRowCount(0);self._choices={};self._proposals={};self._conflicts=set();self._rebuilding=False;self.update_summary()
    def preview(self):
        self._rebuilding=True;self._choices={};self._proposals={}
        data=match_lines(self.text.toPlainText(),self.store.by_id);self.table.setRowCount(len(data));seen=set();count=0;exact_keys={k for _,k,t in data if t=='exact'}
        for i,(raw,key,kind) in enumerate(data):
            check=QTableWidgetItem();check.setData(Qt.UserRole,key)
            status=self.store.status(key) if key else None
            eligible=bool(key and status in ('new','active') and key not in seen and (kind=='exact' or key not in exact_keys))
            check.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable if eligible else Qt.NoItemFlags)
            check.setCheckState(Qt.Checked if eligible and kind=='exact' else Qt.Unchecked)
            if eligible:count+=1;seen.add(key)
            q=self.store.by_id.get(key);name=quest_name(q)+' · '+trader_name(q['trader']) if q else '—'
            result={'exact':l('Точно','Exact'),'suggestion':l('Проверить','Review'),'ambiguous':l('Неоднозначно','Ambiguous'),'unknown':l('Не найдено','Not found')}[kind]
            if status=='done':result=l('Выполнено','Completed')
            elif status=='active':result=l('Уже активно','Already active')
            elif key and not eligible:result=l('Повтор','Duplicate')
            for j,item in enumerate([check,QTableWidgetItem(raw),QTableWidgetItem(name),QTableWidgetItem(result)]):self.table.setItem(i,j,item)
        self.table.resizeRowsToContents();self._rebuilding=False;self.recompute();self.info.setText(l(f'Кандидатов для добавления: {count}. Неточные совпадения не выбраны; проверь их вручную.',f'Candidates to add: {count}. Suggestions are unchecked; review them manually.'))
    def active_selected(self):
        return {self.table.item(i,0).data(Qt.UserRole) for i in range(self.table.rowCount()) if self.table.item(i,0) and self.table.item(i,0).checkState()==Qt.Checked}
    def complete_selected(self):
        return {self.complete_table.item(i,0).data(Qt.UserRole) for i in range(self.complete_table.rowCount()) if self.complete_table.item(i,0) and self.complete_table.item(i,0).checkState()==Qt.Checked}
    def recompute(self,*_):
        if self._rebuilding:return
        self._rebuilding=True
        active=self.active_selected()
        self._proposals,self._conflicts=completion_candidates(self.store.by_id,active,self.store.status) if self.infer.isChecked() else ({},set())
        self.complete_table.setRowCount(len(self._proposals))
        ordered=sorted(self._proposals,key=lambda k:(not self._proposals[k]['default'],quest_name(self.store.by_id[k]).casefold()))
        for i,k in enumerate(ordered):
            record=self._proposals[k];check=QTableWidgetItem();check.setData(Qt.UserRole,k);check.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable)
            check.setCheckState(Qt.Checked if self._choices.get(k,record['default']) else Qt.Unchecked)
            q=self.store.by_id[k];name=quest_name(q)+' · '+trader_name(q['trader'])
            roots=', '.join(quest_name(self.store.by_id[r]) for r in sorted(record['roots']))
            reason=l('Предыдущая часть','Earlier part') if record['default'] else l('Проверить связь','Review link')
            for j,item in enumerate([check,QTableWidgetItem(name),QTableWidgetItem(roots),QTableWidgetItem(reason)]):self.complete_table.setItem(i,j,item)
        self.complete_table.resizeRowsToContents();self._rebuilding=False;self.update_summary()
    def completion_changed(self,item):
        if self._rebuilding or item.column()!=0:return
        self._choices[item.data(Qt.UserRole)]=item.checkState()==Qt.Checked;self.update_summary()
    def mark_completions(self,marked):
        for i in range(self.complete_table.rowCount()):self.complete_table.item(i,0).setCheckState(Qt.Checked if marked else Qt.Unchecked)
    def update_summary(self):
        active=self.active_selected();done=self.complete_selected();new=sum(self.store.status(k)=='new' for k in active)
        self.apply.setEnabled(bool(new or done));self.tabs.setTabText(1,l(f'Выполненные по цепочкам ({len(done)})',f'Completed prerequisites ({len(done)})'))
        label=l(f'Новых активных: {new} · Будет отмечено выполненными: {len(done)}',f'New active: {new} · Mark as completed: {len(done)}')
        if getattr(self,'_conflicts',set()) and self.infer.isChecked():label+=l(' · Конфликт: несколько частей указаны активными; они не будут завершены автоматически.',' · Conflict: multiple parts marked active; they will not be auto-completed.')
        self.summary.setText(label)
    def commit(self):
        active=self.active_selected();completed=self.complete_selected()-active
        changes={k:'active' for k in active if k in self.store.by_id and self.store.status(k)=='new'}
        done={k:'done' for k in completed if k in self._proposals and self.store.status(k)!='done'}
        if not changes and not done:return
        try:self.store.set_statuses({**changes,**done})
        except (OSError,ValueError) as e:QMessageBox.warning(self,l('Ошибка','Error'),str(e));return
        self.added=len(changes);self.completed=len(done);self.accept()
    def choose_images(self):
        paths,_=QFileDialog.getOpenFileNames(self,l('Скриншоты заданий','Quest screenshots'),'','Images (*.png *.jpg *.jpeg *.bmp *.webp)')
        if not paths:return
        self.temp=tempfile.TemporaryDirectory();self.start_ocr(paths[:40])
    def clip_image(self):
        image=QApplication.clipboard().image()
        if image.isNull():
            self.info.setText(l('В буфере нет изображения. Используй Win+Shift+S для снимка.','No image in clipboard. Use Win+Shift+S to capture a region.'));return
        self.temp=tempfile.TemporaryDirectory();path=Path(self.temp.name)/'clipboard.png'
        if not image.save(str(path)):
            self.clean_ocr();return
        self.start_ocr([str(path)])
    def start_ocr(self,paths):
        self.queue=list(paths);self.errors=[];self.ocr_results=[];self.images.setEnabled(False);self.clip.setEnabled(False);self.find.setEnabled(False);self.ocr_lang.setEnabled(False);self.text.setReadOnly(True);self.invalidate();self.next_image()
    def next_image(self):
        if not self.queue:
            self.clean_ocr()
            if self.ocr_results:self.text.appendPlainText('\n'.join(self.ocr_results));self.preview()
            if self.errors:self.info.setText(l('Часть снимков не распознана. ','Some images were not recognized. ')+'; '.join(self.errors)[:550])
            return
        path=self.queue.pop(0);self.info.setText(l('Распознавание: ','Recognizing: ')+Path(path).name)
        reader=QImageReader(path);reader.setAutoTransform(True);size=reader.size()
        if size.isValid() and max(size.width(),size.height())>2400:
            size.scale(2400,2400,Qt.KeepAspectRatio);reader.setScaledSize(size)
        img=reader.read();target=Path(self.temp.name)/'ocr.png'
        if img.isNull() or not img.save(str(target)):
            self.errors.append(Path(path).name);QTimer.singleShot(0,self.next_image);return
        self.process=QProcess(self);self.process.finished.connect(self.ocr_finished);self.process.errorOccurred.connect(self.ocr_error)
        self.process.setProgram('powershell.exe');self.process.setArguments(['-NoLogo','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(__file__).with_name('windows_ocr.ps1')),'-Image',str(target.resolve()),'-Language',self.ocr_lang.currentData()])
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.process.kill);self.timer.start(25000);self.process.start()
    def ocr_error(self,error):
        if error==QProcess.FailedToStart:
            self.timer.stop();self.errors.append(l('Не запустился Windows OCR','Windows OCR failed to start'));self.queue.clear();self.process.deleteLater();self.process=None;self.next_image()
    def ocr_finished(self,code,exit_status):
        self.timer.stop();p=self.process
        if p is None:return
        result=bytes(p.readAllStandardOutput()).decode('utf-8','replace').strip()
        error=bytes(p.readAllStandardError()).decode('utf-8','replace').strip()
        if code==0 and result:self.ocr_results.append(result)
        else:self.errors.append(error.splitlines()[0] if error else l('Пустой результат или тайм-аут','Empty result or timeout'))
        p.deleteLater();self.process=None;self.next_image()
    def clean_ocr(self):
        if self.temp:self.temp.cleanup();self.temp=None
        self.images.setEnabled(sys.platform=='win32');self.clip.setEnabled(sys.platform=='win32');self.ocr_lang.setEnabled(True);self.find.setEnabled(True);self.text.setReadOnly(False)
    def done(self,result):
        if self.process:
            self.process.blockSignals(True);self.timer.stop();self.process.kill();self.process.waitForFinished(1000);self.process=None
        self.clean_ocr();super().done(result)
