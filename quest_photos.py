"""Local user screenshots and attributed, directly linked online previews."""
import hashlib,html,re
from collections import OrderedDict
from uuid import uuid4
from PySide6.QtCore import Qt,QSize,QUrl,QBuffer,QIODevice,QByteArray,QTimer
from PySide6.QtGui import QImageReader,QPixmap,QDesktopServices,QImage,QTextDocument,QPainter,QColor
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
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
# Directly linked, curated online previews. No files are bundled or written to disk.
MAX_BYTES=5*1024*1024
PREVIEW_SIZE=QSize(360,220)

def online_photos(verified):
    result=[]
    for item in (verified or {}).get('online_photos',[]):
        url=QUrl(item.get('url',''));page=QUrl(item.get('page',''))
        if (url.scheme()=='https' and url.host()=='asistarkov.com' and url.port()==-1
            and not url.userInfo() and not url.hasQuery() and not url.hasFragment()
            and re.fullmatch(r'/gorsel/b/[0-9a-f]/[0-9a-f]{2}/[A-Za-z0-9_().-]+\.webp',url.path())
            and page.scheme()=='https' and page.host()=='asistarkov.com' and page.port()==-1
            and not page.userInfo() and not page.hasQuery() and not page.hasFragment()
            and re.fullmatch(r'/en/quest/[a-z0-9-]+/',page.path())):
            result.append(item)
    return result[:6]

def photo_placeholder(message):
    image=QImage(PREVIEW_SIZE,QImage.Format_RGB32);image.fill(QColor('#253741'))
    painter=QPainter(image);painter.setPen(QColor('#d2dce0'))
    painter.drawText(image.rect().adjusted(12,12,-12,-12),Qt.AlignCenter|Qt.TextWordWrap,message);painter.end()
    return image

def decode_online_image(data):
    if not data or len(data)>MAX_BYTES:return QImage()
    buffer=QBuffer();buffer.setData(data);buffer.open(QIODevice.ReadOnly)
    reader=QImageReader(buffer);reader.setAutoTransform(True);size=reader.size()
    if reader.format().data() not in (b'webp',b'png',b'jpeg') or not size.isValid() or size.width()*size.height()>25_000_000:return QImage()
    if max(size.width(),size.height())>1000:reader.setScaledSize(size.scaled(QSize(1000,1000),Qt.KeepAspectRatio))
    return reader.read()

class PhotoBrowser(QTextBrowser):
    """Use Qt's asynchronous network stack, not a web page or blocking download."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.online_enabled=True;self._allowed=set();self._cache=OrderedDict();self._pending={};self._manager=None;self._markup="";self._refresh_pending=False
    def setHtml(self,markup):
        self._markup=markup
        super().setHtml(markup)
    def clear(self):
        self._markup=""
        super().clear()
    def _refresh_images(self):
        self._refresh_pending=False
        if not self._markup:return
        scroll=self.verticalScrollBar().value()
        super().setHtml(self._markup)
        self.verticalScrollBar().setValue(scroll)
    def set_online_sources(self,verified):
        self._allowed={QUrl(item['url']).toString() for item in online_photos(verified)} if self.online_enabled else set()
        for url,reply in list(self._pending.items()):
            if url not in self._allowed:
                self._pending.pop(url,None);reply.abort()
        # Retry failed images when revisiting a different card or toggling photos.
        for url,image in list(self._cache.items()):
            if image.isNull() and url not in self._allowed:self._cache.pop(url,None)
    def loadResource(self,kind,url):
        if kind!=QTextDocument.ImageResource or url.scheme() not in ('https','http'):
            return super().loadResource(kind,url)
        key=url.toString()
        if key not in self._allowed:return QImage()
        if key in self._cache:
            self._cache.move_to_end(key);image=self._cache[key]
            return image if not image.isNull() else photo_placeholder(bi('Фото недоступно · открой источник','Image unavailable · open source'))
        if key not in self._pending:self._begin(key)
        return photo_placeholder(bi('Загрузка фото…','Loading image…'))
    def _begin(self,key):
        if self._manager is None:self._manager=QNetworkAccessManager(self)
        req=QNetworkRequest(QUrl(key))
        req.setAttribute(QNetworkRequest.RedirectPolicyAttribute,QNetworkRequest.ManualRedirectPolicy)
        req.setAttribute(QNetworkRequest.CookieLoadControlAttribute,QNetworkRequest.Manual)
        req.setAttribute(QNetworkRequest.CookieSaveControlAttribute,QNetworkRequest.Manual)
        req.setAttribute(QNetworkRequest.AuthenticationReuseAttribute,QNetworkRequest.Manual)
        req.setTransferTimeout(8000)
        reply=self._manager.get(req);self._pending[key]=reply
        def check_size():
            if reply.bytesAvailable()>MAX_BYTES:reply.abort()
        reply.readyRead.connect(check_size)
        QTimer.singleShot(12000,reply,reply.abort)
        reply.finished.connect(lambda:self._finish(key,reply))
    def _finish(self,key,reply):
        if self._pending.get(key) is not reply:reply.deleteLater();return
        self._pending.pop(key,None)
        data=reply.readAll() if reply.bytesAvailable()<=MAX_BYTES else QByteArray()
        ok=(reply.error()==QNetworkReply.NoError and reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)==200)
        image=decode_online_image(data) if ok else QImage()
        reply.deleteLater();self._install(key,image)
    def _install(self,key,image):
        if key not in self._allowed:return
        self._cache[key]=image;self._cache.move_to_end(key)
        while len(self._cache)>24:self._cache.popitem(last=False)
        preview=image if not image.isNull() else photo_placeholder(bi('Фото недоступно · открой источник','Image unavailable · open source'))
        doc=self.document();doc.addResource(QTextDocument.ImageResource,QUrl(key),preview)
        doc.markContentsDirty(0,doc.characterCount());self.viewport().update()
        if not self._refresh_pending:
            self._refresh_pending=True;QTimer.singleShot(0,self,self._refresh_images)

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

def section_html(store,q,verified=None,online_enabled=True):
    """Inline online previews with source attribution, plus local attachments."""
    body=[f'<h3 style="color:#e5b775">{bi("Фото ориентиров","Landmark screenshots")}</h3>']
    paths=photos(store,q)
    online=online_photos(verified)
    if online:
        toggle=bi('Скрыть онлайн-фото','Hide online photos') if online_enabled else bi('Показать онлайн-фото','Show online photos')
        body.append(f'<p><a style="color:#dfbd88" href="navigator:online-photos">{toggle}</a></p>')
        if online_enabled:
            for item in online:
                name=html.escape(item.get('title_en',item['title']) if english() else item['title'])
                url=html.escape(item['url'],quote=True)
                body.append(f'<p><b>{name}</b><br><a href="{url}"><img width="360" src="{url}"></a></p>')
            for source in sorted({item['page'] for item in online}):
                body.append(f'<p style="color:#a5b5ad">{bi("Источник фото:","Image source:")} <a style="color:#dfbd88" href="{html.escape(source,quote=True)}">Asistarkov / Escape from Tarkov Wiki</a> · <a style="color:#dfbd88" href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA</a> · Battlestate Games. {bi("Нажми на фото для увеличения. Интернет необходим.","Click an image to enlarge. Internet required.")}</p>')
    elif not paths:
        body.append(f'<p style="color:#a5b5ad">{bi("Проверенных снимков в базе пока нет.","No verified screenshots in the database yet.")}</p>')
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
