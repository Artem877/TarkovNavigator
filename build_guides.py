"""Generate factual local quest aid from public Tarkov.dev metadata.
Does not interpret narrative dialogue or invent missing room numbers."""
import json,sys,re
from pathlib import Path
from collections import defaultdict
from guide_display import TARGETS,BODY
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
 if isinstance(v,dict) and isinstance(v.get('id'),str):return [v['id']]
 if isinstance(v,list):return [i for x in v for i in flatten(x)]
 return []
def display(xs,limit=6):return ', '.join(xs[:limit])+ (f' и ещё {len(xs)-limit} вариантов' if len(xs)>limit else '')
def getmaps(o):return ', '.join(dict.fromkeys(index['maps'][i] for i in (o.get('maps') or []) if i in index['maps']))
COMPARE={'>=':'не менее','>':'более','<=':'не более','<':'менее','==':'ровно','=':'ровно','!=':'не равно'}
EFFECTS={'Pain':'болевой шок','Tremor':'тремор','Stun':'оглушение','Dehydration':'обезвоживание','ChronicStaminaFatigue':'сильное истощение','Intoxication':'интоксикация (токсин)'}
def effect(value):
 if value in EFFECTS:return EFFECTS[value]
 if isinstance(value,str) and value.endswith(' Name') and value[:-5] in items:return 'под действием '+name(value[:-5])
 return 'особое состояние (уточнить в задании)'
def body(values):
 return ', '.join(dict.fromkeys(BODY.get(str(x).rsplit('/',1)[-1],'другая зона попадания') for x in values or []))
def target(values):
 values=list(values or [])
 if any(v in values for v in ('Savage','Scav','assaultGroup')):values=[v for v in values if v!='Marksman']
 return ', '.join(dict.fromkeys(TARGETS.get(str(x),'особый противник (уточнить название)') for x in values)) or 'тип не указан'
def groups(value):
 return ' / '.join(dict.fromkeys(' + '.join(names(flatten(group))) for group in value if flatten(group)))
def health(value):
 if not isinstance(value,dict):return ''
 text=', '.join(dict.fromkeys(effect(x) for x in value.get('effects') or []))
 duration=value.get('time') or {}
 if duration.get('value'):text+='; длительность '+COMPARE.get(duration.get('compareMethod'),'')+' '+str(duration['value'])+' с'
 return text
def phrase(o):
 # Extract factual object/place names instead of copying full localized quest prose.
 value=tr.get(o.get('description'),'')
 return value if re.search('[А-Яа-яЁё]',value) else ''
def object_hint(o):
 text=phrase(o)
 text=re.sub(r'^(?:Найти и (?:осмотреть|пометить|собрать)|Найти|Обнаружить|Посетить|Попасть|Обыскать|Вернуться|Пометить|Установить|Собрать)\s+','',text,flags=re.I)
 text=re.split(r'(?:,?\s+на локации\s+|\s+Маркером MS2000|\s+маркером MS2000)',text,maxsplit=1)[0].strip(' .')
 return text if text and text!=phrase(o) and len(text)<=180 else ''
def arena_objective(o):
 text=phrase(o)
 if not re.search(r'Арен[еаы]|TeamFight|BlastGang|Check[Pp]oint|Last\s*Hero|матч',text,re.I):return ''
 if o.get('maps') or o.get('zones'):return ''
 modes=list(dict.fromkeys(re.findall(r'TeamFight|BlastGang|Check[Pp]oint|Last\s*Hero',text,re.I)))
 action='Победа в матче' if re.search(r'выиграть',text,re.I) else 'Участие в матче'
 if 'условие провала' in text.lower():action='Условие провала: поражения'
 if 'трех из шести' in text.lower():action+=': 3 из 6'
 if 'двух матчах подряд' in text.lower():action+=': 2 подряд'
 rank=re.search(r'не ниже (?:второго|2|3|третьего)',text,re.I)
 if rank:action+='; место в команде: не ниже '+('2-го' if ('второго' in rank[0] or '2' in rank[0]) else '3-го')
 digits=re.search(r'Проиграть (\d+)',text,re.I)
 if digits:action+=': '+digits[1]
 return action+('; режимы: '+', '.join(modes) if modes else '')
RAID_TYPES={'shoot','extract','visit','mark','plantItem','plantQuestItem','findQuestItem','findItem','useItem','experience'}
def objective_location(o,places):
 if arena_objective(o):return 'Арена'
 loc=getmaps(o)
 if loc:return loc
 if places:return ', '.join(dict.fromkeys(p['map'] for p in places))
 if o.get('maps') or o.get('zones') or o.get('possibleLocations'):return 'локация уточняется'
 return 'Любая локация' if o['type'] in RAID_TYPES else ''
def trader_name(k):
 return traders_ru.get(traders.get(k,{}).get('name'),'торговца')
traders=read('traders.json');traders_ru=read('traders_ru.json')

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
  typ=o['type'];ct=o.get('count');opt=bool(o.get('optional'));ids=flatten(o.get('items',[]));qs=flatten(o.get('questItem',[]));places=mapping[(tid,o['id'])];loc=objective_location(o,places)
  pointlabels=list(dict.fromkeys(p['map']+(' / '+p['landmark'] if p['landmark'] else '') for p in places))
  where=('; локация: '+loc if loc else '')+('; ориентир по карте: '+display(pointlabels,4) if pointlabels else '')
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
   if object_hint(o):s+='; объект: '+object_hint(o)
  elif typ=='plantItem':
   add(prep,'Предмет для закладки',ids,ct,loc+fir,opt);s='Разместить '+(it or 'предмет по заданию')+amount+where+fir
  elif typ=='plantQuestItem':
   s='Доставить и разместить ранее полученный квестовый предмет: '+(it or 'указанный предмет')+amount+where
   add(prep,'Проверить квестовый инвентарь',qs,ct,'Не обычный схрон. Взять только после получения.',opt)
  elif typ=='findQuestItem':
   s='Найти и забрать '+(it or 'квестовый предмет')+amount+where
   if object_hint(o):s+='; объект поиска: '+object_hint(o)
  elif typ=='giveQuestItem':s='Передать '+(it or 'квестовый предмет')+amount+' торговцу '+q['trader']
  elif typ in ('findItem','giveItem','sellItem'):
   verb={'findItem':'Найти','giveItem':'Передать торговцу','sellItem':'Продать'}[typ];s=verb+' '+(it or 'предметы по условиям')+amount+where+fir
   add(gather if typ=='findItem' else handover, 'Найти' if typ=='findItem' else 'Передать / продать',ids,ct,('Подойдут варианты из списка. ' if len(ids)>1 else '')+('Требуется «найдено в рейде».' if o.get('foundInRaid') else 'Проверь требования к предмету.'),opt)
  elif typ=='visit':
   hint=object_hint(o);arena=arena_objective(o)
   s=(arena if arena else ('Найти / посетить: '+hint if hint else 'Достичь отмеченной зоны'))+where
  elif typ=='extract':
   status={'ExpBonusSurvived':'Выжил','ExpBonusRunner':'Пробежка'}
   s='Эвакуироваться'+amount+where
   if o.get('exitName'):
    exit_hint=re.search(r'(?:через|выходом)\s+[«"]?(.+?)(?:[»"]|\s+на локации|\s+\(в одном рейде\)|$)',phrase(o),re.I)
    transit=re.search(r'переход\s+с\s+(.+?)\s+(?:на|в)\s+(.+?)(?:\s*\(|$)',phrase(o),re.I)
    if transit:s+='; переход: '+transit[1]+' → '+transit[2]
    elif exit_hint:s+='; выход: '+exit_hint[1].strip()
    else:s+='; указанный выход: '+str(o['exitName'])
   if o.get('exitStatus'):s+='; статус: '+', '.join(status.get(x,x) for x in o['exitStatus'])
   if o.get('wearing'):
    s+='; экипировка по условию: '+groups(o['wearing'])
    add(prep,'Снаряжение по условию',flatten(o['wearing']),None,loc,opt)
   if o.get('healthEffect'):s+='; состояние игрока: '+health(o['healthEffect'])
  elif typ=='shoot':
   targets=target(o.get('targetNames'))
   if set(o.get('targetNames') or [])=={'tagillaHelperAgro','bossKillaAgro'}:targets='помощники Минотавра'
   s=('Попасть по цели' if o.get('shotType')=='hit' else 'Устранить')+amount+': '+targets+where
   weapons=names(flatten(o.get('usingWeapon',[])))
   if weapons:s+='; оружие: '+', '.join(weapons)
   else:s+='; оружие: конкретное не указано'
   mods=groups(o.get('usingWeaponMods') or [])
   if mods:s+='; модификации оружия: '+mods
   wear=groups(o.get('wearing') or [])
   if wear:s+='; экипировка по условию: '+wear+(' (проверь допустимое сочетание)' if len(o.get('wearing') or [])>1 else '')
   prohibited=names(flatten(o.get('notWearing',[])))
   if prohibited:s+='; не использовать: '+', '.join(prohibited)
   for key,kind in [('usingWeapon','Оружие по условию'),('usingWeaponMods','Модификация по условию'),('wearing','Снаряжение по условию')]:
    raw=[x for x in flatten(o.get(key,[])) if x in items]
    add(prep,kind,raw,None,loc,opt)
   if o.get('bodyParts'):s+='; зона попадания: '+body(o['bodyParts'])
   d=o.get('distance')
   if d and d.get('value'):s+=f"; дистанция {COMPARE.get(d.get('compareMethod'),'')} {d['value']} м"
   if o.get('timeFromHour') is not None and o.get('timeUntilHour') is not None and o['timeFromHour']!=o['timeUntilHour']:s+=f"; время в игре: {o['timeFromHour']:02d}:00–{o['timeUntilHour']:02d}:00"
   for key,label in [('playerHealthEffect','состояние игрока'),('enemyHealthEffect','состояние цели')]:
    detail=health(o.get(key))
    if detail:s+='; '+label+': '+detail
   if not o.get('playerHealthEffect') and o.get('effects'):s+='; состояние игрока: '+', '.join(effect(x) for x in o['effects'])
  elif typ=='buildWeapon':
   s='Собрать '+(display(names(flatten(o.get('item')))) or 'оружие')
   attrs={'accuracy':'точность','durability':'прочность','effectiveDistance':'прицельная дальность','ergonomics':'эргономика','height':'высота','magazineCapacity':'ёмкость магазина','muzzleVelocity':'скорость пули','recoil':'суммарная отдача','weight':'масса','width':'ширина'}
   for k,v in (o.get('buildAttributes') or {}).items():
    if v.get('value') or v.get('compareMethod') in ('<=','<','=='):
     s+='; '+attrs.get(k,'характеристика')+' '+COMPARE.get(v.get('compareMethod'),'')+' '+str(v.get('value'))
   if o.get('containsAll'):s+='; обязательные детали: '+', '.join(names(flatten(o['containsAll'])))
   if o.get('containsCategory'):s+='; требуются детали определённых категорий — сверить условие'
  elif typ=='useItem':
   ids=flatten(o.get('useAny') or [])
   s='Использовать '+(', '.join(names(ids)) or 'указанный предмет')+amount+where
   add(prep,'Предмет по условию',ids,ct,loc,opt)
  elif typ=='taskStatus':
   other=tasks.get(o.get('task'),{});s='Выполнить связанное задание: '+(tr.get(other.get('name')) or 'уточнить название')
  elif typ=='traderLevel':s='Достичь уровня '+str(o.get('level','—'))+' у торговца '+trader_name(o.get('trader'))
  elif typ=='traderStanding':s='Репутация у торговца '+trader_name(o.get('trader'))+': '+COMPARE.get(o.get('compareMethod'),'')+' '+str(o.get('value','—'))
  elif typ=='skill':
   skill=o.get('skill');skills=itemdata.get('skills',[]);skills=skills.values() if isinstance(skills,dict) else skills
   key=next((x.get('name') for x in skills if x.get('id')==skill),skill)
   s='Развить навык '+(ir.get(key) or {'Attention':'Внимательность','Vitality':'Живучесть','Health':'Здоровье','StressResistance':'Стрессоустойчивость','Charisma':'Харизма'}.get(skill,'по условию'))+' до уровня '+str(o.get('level','—'))
  elif typ=='experience' and o.get('healthEffect'):s='Провести время в указанном состоянии: '+health(o['healthEffect'])+where
  elif typ=='dialogue':s='Поговорить с торговцем: '+', '.join(trader_name(x) for x in o.get('traders',[]))
  elif typ=='globalVariable' and re.search(r'не убивать.*отступников',phrase(o),re.I):s='До сдачи задания не устранять Отступников на Маяке'
  elif typ=='globalVariable' and 'БТР' in phrase(o):s='Пообщаться с водителем БТР'
  else:
   s={'experience':'Получить необходимый опыт','globalVariable':'Выполнить дополнительное условие (подробности в игре)'}.get(typ,'Проверить особое условие')
   s+=amount+where
   if o.get('level'):s+='; уровень '+str(o['level'])
  if reqkeys:s+='; ключи: '+display(names(reqkeys))
  steps.append({'text':s,'optional':opt,'kind':typ,'location':loc or None})
 # Explicitly avoid additive duplicate requirements; preserve objective distinctions.
 result[tid]={'prep':prep,'handover':handover,'gather':gather,'steps':steps,'coverage':'metadata'}
Path('guide_index.json').write_text(json.dumps({'version':1,'snapshot':index['snapshot'],'guides':result},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('generated',len(result),'of',len(index['quests']),'prep rows',sum(bool(x['prep']) for x in result.values()))
