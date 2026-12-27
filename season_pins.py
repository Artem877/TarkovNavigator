"""Private, manual Battle Pass notes and approximate reference areas; never route targets."""
import json, math, uuid
from pathlib import Path

# Existing map metadata anchors, not exact new quest or document coordinates.
AREAS = {
 'customs': [('labels','New Gas','Lay the Cable: наблюдательный пост в районе Новой заправки'),
             ('exits','Перекресток','Lay the Cable: район бывшего Перекрёстка')],
 'reserve': [('labels','Barracks','Failed Retreat: район двух караульных зданий'),
             ('exits','Спуск со скалы','The Mark: район Cliff Descent')],
 'lighthouse': [('exits','Переход на Берег','Trails: район перехода на Берег'),
                ('exits','Тропа через перевал','The Mark: район Mountain Pass')],
 'woods': [('exits','Изба Диких','Trails: район Избы Диких и перехода на Маяк')],
 'shoreline': [('exits','Тропа альпиниста','The Mark: район Climber’s Trail')],
}
def approximate_areas(m,mode):
    result=[]
    for field,name,description in AREAS.get(m['key'],[]):
        if description.startswith('Lay the Cable') and mode!='pvp-season':continue
        row=next((x for x in m[field] if x['name']==name),None)
        if row:result.append((row['pos'],description))
    return result

def unproject(x,y,angle):
    a=math.radians(angle)
    return [round(x*math.cos(a)-y*math.sin(a),2),0,round(-x*math.sin(a)-y*math.cos(a),2)]

class DocumentPins:
    def __init__(self,path):
        self.path=Path(path);self.rows=[];self.warning=''
        if self.path.exists():
            try:
                raw=json.loads(self.path.read_text(encoding='utf-8'))
                if raw.get('version')!=1 or not isinstance(raw.get('pins'),list):raise ValueError('Invalid document pins')
                for r in raw['pins']:
                    if not all(isinstance(r[k],str) for k in ('id','map','label')) or len(r['pos'])!=3 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in r['pos']):raise ValueError('Invalid pin')
                self.rows=raw['pins']
            except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:self.warning=str(e)
    def for_map(self,map_id):return [r for r in self.rows if r['map']==map_id]
    def _save(self,rows):
        if self.warning:raise OSError(self.warning)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps({'version':1,'pins':rows},ensure_ascii=False,indent=2),encoding='utf-8')
        tmp.replace(self.path);self.rows=rows
    def add(self,map_id,label,pos):
        label=label.strip()[:160]
        if not label or len(pos)!=3 or not all(math.isfinite(x) for x in pos):raise ValueError('Invalid pin')
        row=dict(id=uuid.uuid4().hex,map=map_id,label=label,pos=list(pos))
        self._save([*self.rows,row]);return row
    def remove(self,key):self._save([r for r in self.rows if r['id']!=key])
