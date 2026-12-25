"""Presentation-only summaries of indexed prep requirements; never infer missing items or locations."""
from collections import defaultdict
from spawn_groups import landmark_name

CONSUMABLE={'Маркер / устройство','Предмет для закладки'}
KEY='Ключи'
QUEST_ITEM='Проверить квестовый инвентарь'

def note_maps(note, map_names):
    prefix=note.split(' · ',1)[0].split(';',1)[0].strip()
    candidates=tuple(dict.fromkeys(x.strip() for x in prefix.split(',') if x.strip()))
    return candidates if candidates and all(x in map_names for x in candidates) else ()

def card_rows(raw, map_names):
    """Combine certain single-item amounts only within the same map scope."""
    result=[];seen={}
    for r in raw:
        items=tuple(dict.fromkeys(x.strip() for x in r.get('items',[]) if isinstance(x,str) and x.strip()))
        if not items:continue
        kind=r['kind'];note=r.get('note','');maps=note_maps(note,map_names)
        count=r.get('count');count=count if isinstance(count,int) and count>0 else None
        row=dict(kind=kind,items=items,maps=maps,count=count,optional=bool(r.get('optional')),fir='найдено в рейде' in note.casefold())
        if len(items)==1 and (kind in CONSUMABLE or kind==KEY):
            key=(kind,items,tuple(sorted(maps)),row['optional'],row['fir'])
            if key in seen:
                old=seen[key]
                if kind in CONSUMABLE:old['count']=old['count']+count if old['count'] is not None and count is not None else None
                continue
            seen[key]=row
        result.append(row)
    return result

def compact_items(items,limit=2):
    names=', '.join(items[:limit])
    if len(items)>limit:names+=f' (+{len(items)-limit} вариантов)'
    return names

def item_condition(kind,items,optional=False,fir=False):
    """Keep only actionable, concise qualifications."""
    parts=[]
    if len(items)>1:parts.append('варианты / комплект — уточнить')
    if kind==QUEST_ITEM:parts.append('из квестового инвентаря, если уже получен')
    if fir:parts.append('найдено в рейде')
    if optional:parts.append('необязательно')
    return ' · '.join(parts)

def landmarks(points,limit=5):
    """Only indexed, named points; never attach an approximate landmark to a particular item."""
    names=list(dict.fromkeys(landmark_name(p['landmark']) for p in points if p.get('landmark')))
    if limit is None:return names
    return ', '.join(names[:limit])+(f' (+{len(names)-limit})' if len(names)>limit else '')
