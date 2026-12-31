"""Local user-provided screenshots. Never download or redistribute third-party images."""
import hashlib,html
from uuid import uuid4
from PySide6.QtCore import Qt,QSize,QUrl
from PySide6.QtGui import QImageReader,QPixmap,QDesktopServices
from PySide6.QtWidgets import *
from i18n import english

def bi(ru,en):return en if english() else ru
def folder(store,q):
    # Separate profiles, stable quest ID. Never read or edit quest status files.
    identity=store.path.name+':'+store.mode+':'+q['id']
    return store.path.parent/'quest_photos'/hashlib.sha256(identity.encode()).hexdigest()[:32]
def photos(store,q):
    return sorted(folder(store,q).glob('*.png'))
def photo_sources(verified):
    return [(v.get('title_en',v['title']) if english() else v['title'],v['url'])
            for v in (verified or {}).get('photos',[]) if v['url'].startswith('https://')]
def caption(path,fallback):
    try:return path.with_suffix('.txt').read_text(encoding='utf-8')[:200]
    except (OSError,UnicodeError):return fallback
def import_photo(store,q,path):
    reader=QImageReader(str(path));reader.setAutoTransform(True);size=reader.size()
    if not size.isValid() or size.width()*size.height()>50_000_000:raise ValueError('Invalid or excessively large image')
    if max(size.width(),size.height())>1600:reader.setScaledSize(size.scaled(QSize(1600,1600),Qt.KeepAspectRatio))
    image=reader.read()
    if image.isNull():raise ValueError(reader.errorString())
    dest=folder(store,q);dest.mkdir(parents=True,exist_ok=True);p=dest/(uuid4().hex+'.png')
    if not image.save(str(p),'PNG'):raise OSError('Could not save image')
    return p
class PhotoDialog(QDialog):
    def __init__(self,parent,store,q,verified=None):
        super().__init__(parent);self.store=store;self.q=q;self.setWindowTitle(bi('Скриншоты · ','Screenshots · ')+q['en']);self.resize(800,610)
        l=QVBoxLayout(self);hint=QLabel(bi('Добавляй собственные или разрешённые скриншоты. Они хранятся только на твоём ПК в текущем профиле.','Add your own or authorized screenshots. They are kept locally in this profile.'));hint.setWordWrap(True);l.addWidget(hint)
        for title,url in photo_sources(verified):
            b=QPushButton(title);b.clicked.connect(lambda _=False,u=url:QDesktopServices.openUrl(QUrl(u)));l.addWidget(b)
        split=QSplitter();l.addWidget(split,1);self.list=QListWidget();split.addWidget(self.list)
        self.preview=QLabel();self.preview.setAlignment(Qt.AlignCenter);self.preview.setWordWrap(True);self.preview.setMinimumSize(250,220);self.preview.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored);split.addWidget(self.preview);split.setSizes([210,560]);self.list.currentRowChanged.connect(self.render)
        row=QHBoxLayout();l.addLayout(row)
        for txt,fn in [(bi('Добавить фото','Add photo'),self.add),(bi('Подпись','Caption'),self.rename),(bi('Удалить','Remove'),self.remove),(bi('Закрыть','Close'),self.accept)]:
            b=QPushButton(txt);b.clicked.connect(fn);row.addWidget(b)
        self.reload()
    def reload(self):
        self.paths=photos(self.store,self.q);self.list.clear()
        for i,p in enumerate(self.paths,1):
            name=caption(p,f'{bi("Ориентир","Landmark")} {i}')
            item=QListWidgetItem(name);item.setToolTip(name);self.list.addItem(item)
        if self.paths:self.list.setCurrentRow(0)
        else:self.preview.clear();self.preview.setText(bi('Нет локальных фотографий. Добавь собственный или разрешённый скриншот.','No local photos. Add your own or an authorized screenshot.'))
    def render(self,index=None):
        i=self.list.currentRow()
        if 0<=i<len(self.paths):
            pix=QPixmap(str(self.paths[i]));self.preview.setPixmap(pix.scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def resizeEvent(self,e):super().resizeEvent(e);self.render() if hasattr(self,'list') else None
    def add(self):
        files,_=QFileDialog.getOpenFileNames(self,bi('Выбрать скриншоты','Select screenshots'),'','Images (*.png *.jpg *.jpeg *.webp)')
        for path in files:
            try:
                import_photo(self.store,self.q,path)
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

def section_html(store,q,verified=None):
    """Inline local previews; external images are opened only via explicit links."""
    body=[f'<h3 style="color:#e5b775">{bi("Фото ориентиров","Landmark screenshots")}</h3>']
    paths=photos(store,q)
    if not paths:
        body.append(f'<p style="color:#a5b5ad">{bi("Локальные скриншоты пока не добавлены.","No local screenshots have been attached yet.")}</p>')
    for i,path in enumerate(paths[:3],1):
        name=caption(path,f'{bi("Ориентир","Landmark")} {i}')
        url=html.escape(QUrl.fromLocalFile(str(path.resolve())).toString(),quote=True)
        body.append(f'<p><b>{html.escape(name)}</b><br><a href="navigator:photos"><img width="260" src="{url}"></a></p>')
    if len(paths)>3:body.append(f'<p>{bi("Ещё фото в галерее:","More screenshots in gallery:")} {len(paths)-3}</p>')
    for title,url in photo_sources(verified):
        body.append(f'<p><a style="color:#dfbd88" href="{html.escape(url,quote=True)}">{bi("Фото в источнике: ","Pictures in source: ")}{html.escape(title)}</a></p>')
    if not photo_sources(verified) and q.get('url','').startswith('https://'):
        body.append(f'<p><a style="color:#dfbd88" href="{html.escape(q["url"],quote=True)}">{bi("Открыть руководство на вики","Open wiki guide")}</a></p>')
    body.append(f'<p><a style="color:#dfbd88" href="navigator:photos">{bi("Открыть галерею / добавить свои фото","Open gallery / add your photos")}</a></p>')
    return ''.join(body)
