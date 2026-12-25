"""Conservative checklist from already selected map goals, using indexed quest requirements."""
from collections import defaultdict
from quest_model import norm
from i18n import quest_name
from prep_display import note_maps,landmarks,item_condition

CONSUMABLE={'Маркер / устройство','Предмет для закладки'}
KEY='Ключи'
QUEST_ITEM='Проверить квестовый инвентарь'

def scope(note,map_name,map_names):
    """Only treat explicitly identifiable map prefixes as location constraints."""
    candidates=note_maps(note,map_names)
    if candidates:
        return 'here' if map_name in candidates else 'other'
    return 'unknown'

def checklist(goals,map_name,map_names,store,guide_store):
    # A quest with multiple marked points contributes its guide once.
    ids=sorted({g['task'] for g in goals})
    rows={};after=[];missing=[];excluded=0
    titles={k:quest_name(store.by_id.get(k,{})) or k for k in ids}
    for task in ids:
        guide=guide_store.get(task);has=False
        for r in guide.get('prep',[]):
            names=tuple(dict.fromkeys(str(x) for x in r.get('items',[]) if x));kind=r['kind'];optional=bool(r.get('optional'))
            if not names:continue
            local=scope(r.get('note',''),map_name,map_names)
            if local=='other':excluded+=1;continue
            has=True
            # One unambiguous single-item requirement can be summed only if consumable.
            # Alternative item lists stay separate, as do unknown map conditions.
            group='Расходуемые предметы' if kind in CONSUMABLE else 'Ключи' if kind==KEY else 'Квестовый инвентарь' if kind==QUEST_ITEM else 'Экипировка и условия'
            if optional:group='Необязательные требования'
            key=(group,kind,tuple(sorted(norm(n) for n in names)),('reusable' if kind==KEY and len(names)==1 else local))
            if len(names)>1:key=(*key,task)
            count=r.get('count')
            if not isinstance(count,int) or count<1:count=None
            if key not in rows:
                rows[key]={'id':key,'group':group,'kind':kind,'items':names,'count':0,'unknown_count':False,'sources':set(),'notes':set(),'group_counts':set(),'scope':local,'optional':optional}
            row=rows[key];row['sources'].add(task)
            if local=='unknown':row['scope']='unknown'
            if r.get('note'):row['notes'].add(r['note'])
            if len(names)>1:
                row['unknown_count']=True
                if count:row['group_counts'].add(count)
            elif kind in CONSUMABLE:
                if count is None:row['unknown_count']=True
                else:row['count']+=count
            elif kind==KEY:row['count']=1
            elif kind==QUEST_ITEM:
                row['count']+=count or 0
                row['unknown_count']|=count is None
            else:row['unknown_count']=True
        if not has:missing.append(task)
        for group in ('gather','handover'):
            for r in guide.get(group,[]):
                after.append({'task':task,'kind':r['kind'],'items':tuple(r['items']),'count':r.get('count'),'optional':r.get('optional',False),'note':r.get('note','')})
    order={'Ключи':0,'Расходуемые предметы':1,'Экипировка и условия':2,'Квестовый инвентарь':3,'Необязательные требования':4}
    out=sorted(rows.values(),key=lambda r:(order[r['group']],r['items'][0].casefold(),r['kind']))
    for r in out:
        r['sources']=tuple(sorted(r['sources']));r['notes']=tuple(sorted(r['notes']));r['group_counts']=tuple(sorted(r['group_counts']))
    orient={k:landmarks([g for g in goals if g['task']==k],None) for k in ids}
    return {'orientations':orient,'tasks':ids,'titles':titles,'rows':out,'after':after,'missing':missing,'excluded':excluded,'goals':len(goals),'map':map_name}

def quantity(row):
    if row['unknown_count']:return f'{row["count"]}+ (уточнить)' if row['count'] else 'Уточнить'
    if row['kind']==KEY:return '1*'
    return str(row['count']) if row['count'] else 'Уточнить'

def label(row,limit=3):
    names=row['items'];text=', '.join(names[:limit])
    if len(names)>limit:text+=f' (+{len(names)-limit} вариантов)'
    return text

def fingerprint(row):
    return (row['id'],row['sources'],row['count'],row['unknown_count'])
