"""Local user screenshots and attributed, directly linked online previews."""
import hashlib,html,time
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from collections import OrderedDict
from uuid import uuid4
from PySide6.QtCore import Qt,QSize,QUrl,QBuffer,QIODevice,QByteArray,QTimer,Signal
from PySide6.QtGui import QImageReader,QPixmap,QDesktopServices,QImage,QTextDocument,QPainter,QColor
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
from PySide6.QtWidgets import *
from i18n import english
from landmark_source import parse_gallery,valid_page,valid_photo,MAX_PAGE,MAX_IMAGES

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
    return [item for item in (verified or {}).get('online_photos',[]) if valid_photo(item)][:MAX_IMAGES]

def combined_photos(verified,extra=()):
    result=online_photos(verified);seen={item['url'] for item in result}
    for item in extra:
        if valid_photo(item) and item['url'] not in seen:
            result.append(item);seen.add(item['url'])
    return result[:MAX_IMAGES]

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
    gallery_changed=Signal()
    _cooldown_until=0.0
    def __init__(self,parent=None):
        super().__init__(parent)
        self.online_enabled=True;self._allowed=set();self._cache=OrderedDict();self._pending={};self._manager=None;self._markup="";self._refresh_pending=False
        self._source=None;self._gallery_cache=OrderedDict();self._gallery_reply=None
        self._gallery_timer=QTimer(self);self._gallery_timer.setSingleShot(True);self._gallery_timer.timeout.connect(self._start_gallery)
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
    def _select_source(self,source):
        selected=(source['id'],source['page']) if self.online_enabled and source and valid_page(source.get('page')) else None
        if selected==self._source:return
        self._gallery_timer.stop();self._source=selected
        if self._gallery_reply:
            reply=self._gallery_reply;self._gallery_reply=None;reply.abort()
        if selected:
            if selected in self._gallery_cache:
                # Failed requests are retried only after the user deliberately revisits.
                if self._gallery_cache[selected] is None:del self._gallery_cache[selected]
                else:self._gallery_cache.move_to_end(selected);return
            self._gallery_timer.start(450)
    def _gallery_data(self):
        if self._source is None:return [],'none'
        if self._source not in self._gallery_cache:return [],'loading'
        data=self._gallery_cache[self._source]
        if data is None:return [],'failed'
        return data,'ready' if data else 'empty'
    def photo_html(self,store,q,verified,source):
        self.set_online_sources(verified,source)
        extra,state=self._gallery_data()
        return section_html(store,q,verified,self.online_enabled,extra,source,state)
    def set_online_sources(self,verified,source=None):
        self._select_source(source)
        extra,_=self._gallery_data()
        self._allowed={QUrl(item.get('preview',item['url'])).toString() for item in combined_photos(verified,extra)} if self.online_enabled else set()
        for url,reply in list(self._pending.items()):
            if url not in self._allowed:
                self._pending.pop(url,None);reply.abort()
        for url,image in list(self._cache.items()):
            if image.isNull() and url not in self._allowed:self._cache.pop(url,None)
    def _request(self,url,limit):
        # Respect the host's HTTP 429; do not retry automatically or use alternate hosts.
        if time.monotonic()<PhotoBrowser._cooldown_until:return None
        if self._manager is None:self._manager=QNetworkAccessManager(self)
        req=QNetworkRequest(QUrl(url))
        req.setAttribute(QNetworkRequest.RedirectPolicyAttribute,QNetworkRequest.ManualRedirectPolicy)
        req.setAttribute(QNetworkRequest.CookieLoadControlAttribute,QNetworkRequest.Manual)
        req.setAttribute(QNetworkRequest.CookieSaveControlAttribute,QNetworkRequest.Manual)
        req.setAttribute(QNetworkRequest.AuthenticationReuseAttribute,QNetworkRequest.Manual)
        req.setTransferTimeout(8000)
        reply=self._manager.get(req)
        def check_size():
            if reply.bytesAvailable()>limit:reply.abort()
        reply.readyRead.connect(check_size);QTimer.singleShot(12000,reply,reply.abort)
        return reply
    def _response(self,reply,limit):
        status=reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)
        if status==429:
            delay=60
            try:
                header=bytes(reply.rawHeader(b'Retry-After')).decode('ascii')
                if header.isdigit():delay=max(delay,int(header))
                elif header:delay=max(delay,(parsedate_to_datetime(header)-datetime.now(timezone.utc)).total_seconds())
            except (ValueError,TypeError,OverflowError):pass
            PhotoBrowser._cooldown_until=max(PhotoBrowser._cooldown_until,time.monotonic()+delay)
        return reply.readAll() if reply.error()==QNetworkReply.NoError and status==200 and reply.bytesAvailable()<=limit else QByteArray()
    def showEvent(self,event):
        super().showEvent(event)
        if self._source and self._source not in self._gallery_cache and not self._gallery_reply:self._gallery_timer.start(450)
    def hideEvent(self,event):
        self._gallery_timer.stop()
        if self._gallery_reply:
            reply=self._gallery_reply;self._gallery_reply=None;reply.abort()
        super().hideEvent(event)
    def _start_gallery(self):
        if not self.isVisible():return
        key=self._source
        if not key or key in self._gallery_cache or self._gallery_reply:return
        reply=self._request(key[1],MAX_PAGE)
        if reply is None:self._store_gallery(key,None);return
        self._gallery_reply=reply
        reply.finished.connect(lambda:self._finish_gallery(key,reply))
    def _finish_gallery(self,key,reply):
        if self._gallery_reply is not reply:reply.deleteLater();return
        self._gallery_reply=None;data=self._response(reply,MAX_PAGE);reply.deleteLater()
        self._store_gallery(key,parse_gallery(bytes(data),key[0],key[1]) if data else None)
    def _store_gallery(self,key,data):
        if key!=self._source:return
        self._gallery_cache[key]=data;self._gallery_cache.move_to_end(key)
        while len(self._gallery_cache)>32:self._gallery_cache.popitem(last=False)
        self.gallery_changed.emit()
    def loadResource(self,kind,url):
        if kind!=QTextDocument.ImageResource or url.scheme() not in ('https','http'):
            return super().loadResource(kind,url)
        key=url.toString()
        if key not in self._allowed:return QImage()
        if key in self._cache:
            self._cache.move_to_end(key);image=self._cache[key]
            return image if not image.isNull() else photo_placeholder(bi('Фото недоступно · открой источник','Image unavailable · open source'))
        if key not in self._pending:
            if time.monotonic()<PhotoBrowser._cooldown_until:
                self._cache[key]=QImage()
                return photo_placeholder(bi("Фото временно недоступно · открой источник","Image temporarily unavailable · open source"))
            self._begin(key)
        return photo_placeholder(bi('Загрузка фото…','Loading image…'))
    def _begin(self,key):
        reply=self._request(key,MAX_BYTES)
        if reply is None:
            QTimer.singleShot(0,self,lambda:self._install(key,QImage()));return
        self._pending[key]=reply
        reply.finished.connect(lambda:self._finish(key,reply))
    def _finish(self,key,reply):
        if self._pending.get(key) is not reply:reply.deleteLater();return
        self._pending.pop(key,None);data=self._response(reply,MAX_BYTES)
        image=decode_online_image(data) if data else QImage()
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

def section_html(store,q,verified=None,online_enabled=True,extra=(),source=None,state="none"):
    """Inline online previews with source attribution, plus local attachments."""
    body=[f'<h3 style="color:#e5b775">{bi("Фото ориентиров","Landmark screenshots")}</h3>']
    paths=photos(store,q)
    online=combined_photos(verified,extra)
    source_page=source.get("page","") if source else ""
    if online or valid_page(source_page):
        toggle=bi('Скрыть онлайн-фото','Hide online photos') if online_enabled else bi('Показать онлайн-фото','Show online photos')
        body.append(f'<p><a style="color:#dfbd88" href="navigator:online-photos">{toggle}</a></p>')
        if online_enabled:
            for item in online:
                name=html.escape(item.get('title_en',item['title']) if english() else item['title'])
                url=html.escape(item['url'],quote=True)
                preview=html.escape(item.get("preview",item["url"]),quote=True)
                body.append(f'<p><b>{name}</b><br><a href="{url}"><img width="360" src="{preview}"></a></p>')
            if valid_page(source_page):
                if state=='loading':body.append(f'<p style="color:#a5b5ad">{bi("Загрузка галереи ориентиров…","Loading landmark gallery…")}</p>')
                elif state=='failed':body.append(f'<p style="color:#a5b5ad">{bi("Галерея не загрузилась или не прошла проверку. Открой источник; попробовать снова можно при повторном выборе задания.","Gallery unavailable or could not be verified. Open the source; revisit the quest to try again.")}</p>')
                elif state=='empty' and not online:body.append(f'<p style="color:#a5b5ad">{bi("В источнике пока нет фотографий.","The source has no pictures yet.")}</p>')
                body.append(f'<p><a style="color:#dfbd88" href="{html.escape(source_page,quote=True)}">{bi("Открыть галерею в источнике","Open source gallery")}</a></p>')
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
