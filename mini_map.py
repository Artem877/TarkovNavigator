"""Small static preview using the same map-coordinate transform as full view."""
from i18n import tr,english,quest_name,secondary_name,map_name,trader_name
import json,math,xml.etree.ElementTree as ET
from pathlib import Path
from PySide6.QtCore import Qt,QRectF,QPointF,QByteArray
from PySide6.QtGui import QPixmap,QPainter,QColor,QPen,QFont
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QLabel,QSizePolicy
from route_model import project,rotated_bounds
BASE=Path(__file__).resolve().parent
class QuestMiniMap(QLabel):
    def __init__(self,parent=None,maps=None,cache=None):
        super().__init__(parent);self.setAlignment(Qt.AlignCenter);self.setMinimumHeight(190);self.setMaximumHeight(210);self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed);self.setStyleSheet('background:#111917;border:1px solid #35443e;border-radius:6px;')
        self.maps=maps if maps is not None else {m['id']:m for m in json.loads((BASE/'map_index.json').read_text(encoding='utf-8'))['maps']};self.cache=cache if cache is not None else {};self.last=None
    def background(self,m):
        svg=m.get('svg');layer=m.get('layer');key=(svg,layer)
        if not svg or not (BASE/'maps'/svg).is_file():return None
        if key in self.cache:return self.cache[key]
        try:
            root=ET.parse(BASE/'maps'/svg).getroot()
            groups=[g for g in root if g.tag.split('}')[-1]=='g' and g.get('id')]
            if any(g.get('id')==layer for g in groups):
                for g in groups:
                    if g.get('id')!=layer and g.get('data-keep-with-group')!=layer:root.remove(g)
            ET.register_namespace('','http://www.w3.org/2000/svg')
            renderer=QSvgRenderer(QByteArray(ET.tostring(root,encoding='utf-8')))
            if not renderer.isValid():return None
            sz=renderer.viewBoxF();ratio=sz.width()/max(1,sz.height());w,h=(640,int(640/ratio)) if ratio>=1 else (int(640*ratio),640)
            pix=QPixmap(max(1,w),max(1,h));pix.fill(Qt.transparent);p=QPainter(pix);renderer.render(p,QRectF(0,0,w,h));p.end()
            self.cache[key]=pix
            while len(self.cache)>2:self.cache.pop(next(iter(self.cache)))
            return pix
        except Exception:return None
    def show_quest(self,mid,task):
        self.last=(mid,task)
        m=self.maps.get(mid)
        if not m or not task:self.clear();self.setText(tr('Нет координат для предпросмотра'));return []
        points=[q for q in m['quests'] if q['task']==task]
        if not points:self.clear();self.setText(tr('Нет координат на этой локации'));return []
        rot=m['rotation'];bounds=m.get('bounds')
        if bounds:
            x0,y0,x1,y1=rotated_bounds(bounds,rot)
        else:
            coords=[project(o['pos'],rot) for k in ('spawns','exits','quests') for o in m[k]]
            x0=min(x for x,y in coords)-10;y0=min(y for x,y in coords)-10;x1=max(x for x,y in coords)+10;y1=max(y for x,y in coords)+10
        w,h=max(300,self.width()-8),190
        pix=QPixmap(w,h);pix.fill(QColor('#111917'));p=QPainter(pix);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
        scale=min((w-32)/max(1,x1-x0),(h-20)/max(1,y1-y0))
        dx=(w-(x1-x0)*scale)/2;dy=(h-(y1-y0)*scale)/2
        def xy(pos):
            x,y=project(pos,rot);return QPointF(dx+(x-x0)*scale,dy+(y-y0)*scale)
        img=self.background(m)
        if img and m.get('svgBounds'):
            a,b,c,d=rotated_bounds(m['svgBounds'],rot)
            rect=QRectF(dx+(a-x0)*scale,dy+(b-y0)*scale,(c-a)*scale,(d-b)*scale)
            p.drawPixmap(rect,img,QRectF(img.rect()))
        else:
            p.setPen(QPen(QColor('#30404e')))
            for xx in range(10,w,25):p.drawLine(xx,0,xx,h)
            for yy in range(10,h,25):p.drawLine(0,yy,w,yy)
        # Cluster coincident markers to keep preview legible; remaining exact points visible on full map.
        displayed=[]
        for i,q in enumerate(points,1):
            pos=xy(q['pos'])
            if not(8<=pos.x()<w-8 and 8<=pos.y()<h-8):continue
            if any(math.hypot(pos.x()-v.x(),pos.y()-v.y())<12 for v in displayed):continue
            displayed.append(pos);p.setBrush(QColor('#ffd483'));p.setPen(QPen(QColor('#18212d'),2));p.drawEllipse(pos,7,7)
            p.setPen(QColor('#18212d'));p.setFont(QFont('Segoe UI',7,QFont.Bold));p.drawText(QRectF(pos.x()-7,pos.y()-7,14,14),Qt.AlignCenter,str(i))
        p.setPen(QColor('#b7c4d2'));p.setFont(QFont('Segoe UI',8));p.drawText(QRectF(6,4,w-12,16),Qt.AlignLeft, tr('Карта: Shebuka / Tarkov.dev') if img else tr('Координатная схема'))
        p.end();self.setPixmap(pix);self.setToolTip(tr('Жёлтые метки — цели выбранного задания. Близкие точки могут перекрываться. Полная карта доступна ниже.'))
        return points
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.last:self.show_quest(*self.last)
