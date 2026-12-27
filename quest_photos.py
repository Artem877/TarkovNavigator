"""Local user-provided screenshots. Never download or redistribute third-party images."""
import hashlib,html
from pathlib import Path
from uuid import uuid4
from PySide6.QtCore import Qt,QSize,QUrl
from PySide6.QtGui import QImageReader,QPixmap,QDesktopServices
from PySide6.QtWidgets import *
from i18n import english
from season_content import photo_sources,entry_for
def bi(ru,en):return en if english() else ru
def folder(store,q):
    # Curated names remain stable even if an upstream task ID appears later.
    entry=entry_for(q);identity='1.4:'+entry['key'] if entry else q['id']
    return store.path.parent/'quest_photos'/hashlib.sha256(identity.encode()).hexdigest()[:32]
def photos(store,q):
    return sorted(folder(store,q).glob('*.png'))
def photo_button_text(store,q):return bi('Скриншоты','Screenshots')+(f' ({len(photos(store,q))})' if q else '')
class PhotoDialog(QDialog):
    def __init__(self,parent,store,q):
        super().__init__(parent);self.store=store;self.q=q;self.setWindowTitle(bi('Скриншоты · ','Screenshots · ')+q['en']);self.resize(800,610)
        l=QVBoxLayout(self);hint=QLabel(bi('Добавляй собственные или разрешённые скриншоты. Они хранятся только на твоём ПК и доступны для этого квеста во всех режимах.','Add your own or authorized screenshots. They are kept locally and shared across game modes for this quest.'));hint.setWordWrap(True);l.addWidget(hint)
        for title,url in photo_sources(q):
            b=QPushButton(title);b.clicked.connect(lambda _=False,u=url:QDesktopServices.openUrl(QUrl(u)));l.addWidget(b)
        split=QSplitter();l.addWidget(split,1);self.list=QListWidget();split.addWidget(self.list)
        self.preview=QLabel();self.preview.setAlignment(Qt.AlignCenter);self.preview.setWordWrap(True);self.preview.setMinimumSize(250,220);split.addWidget(self.preview);split.setSizes([210,560]);self.list.currentRowChanged.connect(self.render)
        row=QHBoxLayout();l.addLayout(row)
        for txt,fn in [(bi('Добавить фото','Add photo'),self.add),(bi('Подпись','Caption'),self.rename),(bi('Удалить','Remove'),self.remove),(bi('Закрыть','Close'),self.accept)]:
            b=QPushButton(txt);b.clicked.connect(fn);row.addWidget(b)
        self.reload()
    def reload(self):
        self.paths=photos(self.store,self.q);self.list.clear()
        for i,p in enumerate(self.paths,1):
            caption=p.with_suffix('.txt')
            try:name=caption.read_text(encoding='utf-8') if caption.exists() else f'{bi("Ориентир","Landmark")} {i}'
            except OSError:name=f'{bi("Ориентир","Landmark")} {i}'
            item=QListWidgetItem(name);item.setToolTip(name);self.list.addItem(item)
        if self.paths:self.list.setCurrentRow(0)
        else:self.preview.clear();self.preview.setText(bi('Нет локальных фотографий. Добавь файл или открой иллюстрированное руководство выше.','No local photos. Add a file or open the illustrated guide above.'))
    def render(self,index=None):
        i=self.list.currentRow()
        if 0<=i<len(self.paths):
            pix=QPixmap(str(self.paths[i]));self.preview.setPixmap(pix.scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def resizeEvent(self,e):super().resizeEvent(e);self.render() if hasattr(self,'list') else None
    def add(self):
        files,_=QFileDialog.getOpenFileNames(self,bi('Выбрать скриншоты','Select screenshots'),'','Images (*.png *.jpg *.jpeg *.webp)')
        for path in files:
            try:
                reader=QImageReader(path);reader.setAutoTransform(True);size=reader.size()
                if not size.isValid() or size.width()*size.height()>50_000_000:raise ValueError('Invalid or excessively large image')
                if max(size.width(),size.height())>1600:reader.setScaledSize(size.scaled(QSize(1600,1600),Qt.KeepAspectRatio))
                image=reader.read()
                if image.isNull():raise ValueError(reader.errorString())
                dest=folder(self.store,self.q);dest.mkdir(parents=True,exist_ok=True);p=dest/(uuid4().hex+'.png')
                if not image.save(str(p),'PNG'):raise OSError('Could not save image')
            except (ValueError,OSError) as exc:QMessageBox.warning(self,bi('Фото не добавлено','Photo not added'),str(exc))
        self.reload()
    def rename(self):
        i=self.list.currentRow()
        if i<0:return
        caption,ok=QInputDialog.getText(self,bi('Подпись','Caption'),bi('Ориентир','Landmark'),text=self.list.currentItem().text())
        if ok:
            try:self.paths[i].with_suffix('.txt').write_text(caption[:200],encoding='utf-8');self.reload()
            except OSError as exc:QMessageBox.warning(self,'Error',str(exc))
    def remove(self):
        i=self.list.currentRow()
        if i<0:return
        if QMessageBox.question(self,bi('Удалить локальную копию?','Remove local copy?'),bi('Исходный файл не изменится.','The original file is not changed.'))!=QMessageBox.Yes:return
        try:self.paths[i].unlink();self.paths[i].with_suffix('.txt').unlink(missing_ok=True);self.reload()
        except OSError as exc:QMessageBox.warning(self,'Error',str(exc))

def append_section(markup,store,q):
    # Local files only; remote sources open in the user's browser instead of embedding.
    title=bi('Фото ориентиров','Landmark screenshots')
    body=[f'<h3 style="color:#e5b775">{title}</h3>']
    for path in photos(store,q)[:3]:
        caption=path.with_suffix('.txt')
        try:name=caption.read_text(encoding='utf-8') if caption.exists() else bi('Локальный скриншот','Local screenshot')
        except OSError:name=bi('Локальный скриншот','Local screenshot')
        url=html.escape(QUrl.fromLocalFile(str(path.resolve())).toString(),quote=True)
        body.append(f'<p><b>{html.escape(name)}</b><br><img width="260" src="{url}"></p>')
    for title,url in photo_sources(q):
        body.append(f'<p><a style="color:#dfbd88" href="{html.escape(url,quote=True)}">{html.escape(title)}</a></p>')
    body.append(f'<p><a style="color:#dfbd88" href="navigator:photos">{bi("Открыть галерею / добавить свои фото","Open gallery / add your photos")}</a></p>')
    return markup.replace('</body>', ''.join(body)+'</body>')
