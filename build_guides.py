"""Generate factual local quest aid from public Tarkov.dev metadata.
Does not interpret narrative dialogue or invent missing room numbers."""
import json,sys
from pathlib import Path
from collections import defaultdict
src=Path(sys.argv[1])
def read(n):return json.loads((src/n).read_text(encoding='utf-8'))['data']
taskdata=read('tasks.json');tasks=taskdata['tasks'];tr=read('tasks_ru.json');itemdata=read('items.json');ir=read('items_ru.json')
items={**itemdata['items'],**taskdata['questItems']}
index=json.loads(Path('quest_index.json').read_text(encoding='utf-8'));maps=json.loads(Path('map_index.json').read_text(encoding='utf-8'))['maps']
mapping=defaultdict(list)
for m in maps:
 for p in m['quests']:mapping[(p['task'],p['objective'])].append({'map':m['name'],'landmark':p['landmark'],'id':p['id'],'height':p['pos'][1]})
def name(i):
 item=items.get(i,{})
 key=item.get('name','')
 return ir.get(key) or tr.get(key) or item.get('normalizedName') or 'неопознанный предмет ('+str(i)+')'
def names(ids):return list(dict.fromkeys(name(i) for i in ids if isinstance(i,str)))
def flatten(v):
 if isinstance(v,str):return [v]
 if isinstance(v,list):return [i for x in v for i in flatten(x)]
 return []
def display(xs,limit=6):return ', '.join(xs[:limit])+ (f' и ещё {len(xs)-limit} вариантов' if len(xs)>limit else '')
def getmaps(o):return ', '.join(dict.fromkeys(index['maps'].get(i,i) for i in o.get('maps',[]) if i in index['maps']))
result={}
for q in index['quests']:
 tid=q['id'];t=tasks.get(tid)
 if not t:continue
 prep=[];steps=[];handover=[];gather=[]
 def add(dest,kind,ids,count=None,note='',opt=False):
  ns=names(ids)
  if ns:dest.append({'kind':kind,'items':ns,'count':count,'note':note,'optional':opt})
 for k in t.get('neededKeys',[]) or []:
  ids=flatten(k.get('keys',[]));loc=index['maps'].get(k.get('map'),'')
  add(prep,'Ключи',ids,None,loc+' · проверь, какие двери нужны; варианты ключей возможны.')
 for o in t.get('objectives',[]):
  typ=o['type'];ct=o.get('count');opt=bool(o.get('optional'));ids=flatten(o.get('items',[]));qs=flatten(o.get('questItem',[]));loc=getmaps(o);places=mapping[(tid,o['id'])]
  pointlabels=list(dict.fromkeys(p['map']+(' / '+p['landmark'] if p['landmark'] else '') for p in places))
  where='; ориентир по карте: '+display(pointlabels,4) if pointlabels else ('; локация: '+loc if loc else '')
  amount=f' ×{ct}' if ct else ''
  fir='; требуется статус «найдено в рейде»' if o.get('foundInRaid') else ''
  reqkeys=flatten(o.get('requiredKeys',[]))
  if reqkeys:
   # neededKeys may be absent, keep objective-only key requirements too
   existing={x for p in prep if p['kind']=='Ключи' for x in p['items']}
   remaining=[x for x in reqkeys if name(x) not in existing]
   add(prep,'Ключи',remaining,None,loc+' · варианты по цели; проверь дверь.',opt)
  it=display(names(ids or qs))
  if typ=='mark':
   marker=flatten(o.get('markerItem',[])) or ids
   add(prep,'Маркер / устройство',marker,ct,loc,opt);s='Установить '+(display(names(marker)) or 'устройство')+amount+where
  elif typ=='plantItem':
   add(prep,'Предмет для закладки',ids,ct,loc+fir,opt);s='Разместить '+(it or 'предмет по заданию')+amount+where+fir
  elif typ=='plantQuestItem':
   s='Доставить и разместить ранее полученный квестовый предмет: '+(it or 'указанный предмет')+amount+where
   add(prep,'Проверить квестовый инвентарь',qs,ct,'Не обычный схрон. Взять только после получения.',opt)
  elif typ=='findQuestItem':
   s='Найти и забрать '+(it or 'квестовый предмет')+amount+where
  elif typ=='giveQuestItem':s='Передать '+(it or 'квестовый предмет')+amount+' торговцу '+q['trader']
  elif typ in ('findItem','giveItem','sellItem'):
   verb={'findItem':'Найти','giveItem':'Передать торговцу','sellItem':'Продать'}[typ];s=verb+' '+(it or 'предметы по условиям')+amount+where+fir
   add(gather if typ=='findItem' else handover, 'Найти' if typ=='findItem' else 'Передать / продать',ids,ct,('Подойдут варианты из списка. ' if len(ids)>1 else '')+('Требуется «найдено в рейде».' if o.get('foundInRaid') else 'Проверь требования к предмету.'),opt)
  elif typ=='visit':s='Посетить отмеченную зону'+where
  elif typ=='extract':
   status={'ExpBonusSurvived':'Выжил','ExpBonusRunner':'Пробежка'}
   s='Эвакуироваться'+amount+where
   if o.get('exitName'):s+='; указанный выход: '+str(o['exitName'])
   if o.get('exitStatus'):s+='; статус: '+', '.join(status.get(x,x) for x in o['exitStatus'])
  elif typ=='shoot':
   s='Выполнить игровую цель по противникам'+amount+where
   # Equipment only if item identifiers are explicit, not guesswork.
   for key,kind in [('usingWeapon','Оружие по условию'),('usingWeaponMods','Модификация по условию'),('wearing','Снаряжение по условию')]:
    raw=[x for x in flatten(o.get(key,[])) if x in items]
    add(prep,kind,raw,None,'Проверь сочетание, варианты и дополнительные условия.',opt)
   if o.get('usingWeapon'):s+='; оружие: '+display(names([x for x in flatten(o['usingWeapon']) if x in items]))
   if o.get('targetNames'):s+='; тип цели: '+', '.join({'Any':'любая','Scav':'Дикий','Pmc':'ЧВК'}.get(str(x),str(x)) for x in o['targetNames'])
   if o.get('bodyParts'):s+='; зона попадания: '+', '.join(map(str,o['bodyParts']))
   d=o.get('distance')
   if d and d.get('value'):s+=f"; дистанция {d.get('compareMethod','')} {d['value']} м"
   if o.get('timeFromHour')!=o.get('timeUntilHour'):s+=f"; часы {o.get('timeFromHour')}–{o.get('timeUntilHour')}"
   if o.get('wearing') or o.get('notWearing') or o.get('effects') or o.get('healthEffect'):s+='; есть ограничения снаряжения или состояния — сверь подробные условия.'
  elif typ=='buildWeapon':
   s='Собрать '+(display(names(flatten(o.get('item')))) or 'оружие')+' по заданным параметрам; сверить точные характеристики и комплектующие по руководству.'
  else:
   s={'traderLevel':'Достичь требуемого уровня торговца','skill':'Достичь требуемого уровня навыка','experience':'Получить необходимый опыт','useItem':'Использовать указанный предмет','taskStatus':'Выполнить зависимое задание','globalVariable':'Выполнить дополнительное условие','dialogue':'Завершить диалог','traderStanding':'Достичь нужной репутации'}.get(typ,'Проверить особое условие')
   s+=amount+where
   if o.get('level'):s+='; уровень '+str(o['level'])
  if reqkeys:s+='; ключи: '+display(names(reqkeys))
  steps.append({'text':s,'optional':opt,'kind':typ})
 # Explicitly avoid additive duplicate requirements; preserve objective distinctions.
 result[tid]={'prep':prep,'handover':handover,'gather':gather,'steps':steps,'coverage':'metadata'}
Path('guide_index.json').write_text(json.dumps({'version':1,'snapshot':index['snapshot'],'guides':result},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('generated',len(result),'of',len(index['quests']),'prep rows',sum(bool(x['prep']) for x in result.values()))
