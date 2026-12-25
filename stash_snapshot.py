"""Read-only inventory name index; no optimization, screenshot rendering or live connection."""
import json
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class SnapshotItem:
    name:str
    parent:str

class StashSnapshot:
    def __init__(self,items):
        self.items=items
    @classmethod
    def load(cls,path):
        raw=json.loads(Path(path).read_text(encoding='utf-8'))
        if not isinstance(raw,dict) or raw.get('version')!=1 or not isinstance(raw.get('items'),dict) or not isinstance(raw.get('grids'),dict):
            raise ValueError('Файл не является проектом Stash Lab версии 1.')
        records=raw['items'];grids=raw['grids']
        if 'root' not in grids or 'root' in records:raise ValueError('Некорректный основной схрон.')
        items={}
        for key,row in records.items():
            if not isinstance(row,dict) or row.get('id')!=key or not isinstance(row.get('name'),str) or not row['name'].strip() or not isinstance(row.get('parent'),str):
                raise ValueError('Некорректная запись предмета.')
            items[key]=SnapshotItem(row['name'],row['parent'])
        for key,item in items.items():
            seen={key};parent=item.parent
            while parent!='root':
                if parent in seen or parent not in items or parent not in grids or records[parent].get('category')!='Контейнер':
                    raise ValueError('Некорректная вложенность контейнеров.')
                seen.add(parent);parent=items[parent].parent
        return cls(items)
    def name(self,key):
        return 'Основной схрон' if key=='root' else self.items[key].name
