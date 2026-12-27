"""Compact catalog and personal statuses. No network or game integration."""
import json,re,unicodedata
from pathlib import Path
from PySide6.QtCore import QObject,Signal,QStandardPaths
from catalog_data import catalogue,valid_mode,progress_name

BASE=Path(__file__).resolve().parent
STATUSES={'new':'Не начато','active':'Активно','done':'Выполнено'}
def norm(s):
    return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',str(s)).casefold().replace('ё','е'),flags=re.UNICODE))
def matches(query,*texts):
    key=norm(' '.join(str(t) for t in texts))
    return all(token in key for token in norm(query).split())

class QuestStore(QObject):
    changed=Signal(str)
    def __init__(self,path=None,mode="regular"):
        super().__init__()
        self.mode=valid_mode(mode)
        self.path=Path(path) if path is not None else Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))/progress_name('quest_status',self.mode)
        self.data=catalogue(self.mode)['catalog']
        self.by_id={q['id']:q for q in self.data['quests']}
        self.statuses={}
        self.load_warning=''
        if self.path.exists():
            try:
                raw=json.loads(self.path.read_text(encoding='utf-8'))
                if raw.get('version')!=1 or not isinstance(raw.get('statuses'),dict):raise ValueError('Неизвестный формат статусов')
                self.statuses={k:v for k,v in raw['statuses'].items() if isinstance(k,str) and v in STATUSES and v!='new'}
                for old,new in self.data.get('curated_aliases',{}).items():
                    if old in self.statuses:self.statuses.setdefault(new,self.statuses.pop(old))
            except (OSError,ValueError,TypeError) as e:
                self.load_warning=str(e)
    def status(self,key):return self.statuses.get(key,'new')
    def active_ids(self):return {k for k,v in self.statuses.items() if v=='active' and k in self.by_id}
    def set_status(self,key,status):
        self.set_statuses({key:status})
    def set_statuses(self,changes):
        """One atomic write and a single bulk signal for a confirmed import."""
        if any(k not in self.by_id or v not in STATUSES for k,v in changes.items()):
            raise ValueError('Неизвестное задание или статус')
        if self.load_warning:raise OSError('Не удалось прочитать старые статусы: '+str(self.path))
        actual={k:v for k,v in changes.items() if self.status(k)!=v}
        if not actual:return 0
        updated=dict(self.statuses)
        for key,status in actual.items():
            if status=='new':updated.pop(key,None)
            else:updated[key]=status
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps({'version':1,'statuses':updated},ensure_ascii=False,indent=2),encoding='utf-8')
        tmp.replace(self.path)
        self.statuses=updated
        self.changed.emit(next(iter(actual)) if len(actual)==1 else '')
        return len(actual)
