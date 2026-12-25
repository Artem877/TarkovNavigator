"""Generate compact offline coordinate index from public Tarkov.dev JSON.
Usage: python build_map_data.py path/to/downloaded/sources
Sources are documented in MAPS.md. Does not use any game process or files.
"""
import json,sys,math
from pathlib import Path
from collections import defaultdict
from datetime import date
src=Path(sys.argv[1])
def read(n):return json.loads((src/n).read_text(encoding='utf-8'))
maps=read('maps.json')['data']['maps']; mr=read('maps_ru.json')['data']
tasks=read('tasks.json')['data']['tasks']; tr=read('tasks_ru.json')['data']
mm=read('maps.json.source')
meta={}
for a in mm:
 for v in a['maps']:
  if v.get('projection')=='interactive':
   for k in [v['key'],*v.get('altMaps',[])]:meta[k]=v
def point(p):
 if not isinstance(p,dict):return None
 try:
  result=[round(float(p[k]),2) for k in ('x','y','z')]
  return result if all(math.isfinite(x) for x in result) else None
 except (KeyError,ValueError,TypeError):return None
def distance(a,b):return math.hypot(a[0]-b[0],a[2]-b[2])
def translate(t,table):return table.get(t,t) or t
quest_types={'visit':'Посетить зону','mark':'Отметить объект','plantItem':'Разместить предмет','plantQuestItem':'Разместить квестовый предмет','findQuestItem':'Найти квестовый предмет','shoot':'Цель в зоне','useItem':'Использовать предмет','findItem':'Найти предмет','extract':'Эвакуироваться'}
result={'version':1,'snapshot':str(date.today()),'mode':'regular','maps':[]}
quest_index=defaultdict(list)
from route_model import project,rotated_bounds
traders={}
if (src/'traders.json').exists() and (src/'traders_ru.json').exists():
 tt=read('traders.json')['data'];tl=read('traders_ru.json')['data']
 traders={k:translate(v.get('name',k),tl) for k,v in tt.items()}

for t in tasks.values():
 title=translate(t['name'],tr)
 if title==t['name']:title=t.get('normalizedName',t['id'])
 for o in t.get('objectives',[]):
  typestr=quest_types.get(o.get('type'),'Цель на карте')
  common={'task':t['id'],'title':title,'trader':traders.get(t.get('trader'),'—'),'level':t.get('minPlayerLevel') or 0,'objective':o['id'],'type':typestr,'optional':bool(o.get('optional')),'url':t.get('wikiLink','')}
  zones=defaultdict(list)
  for zone in o.get('zones',[]) or []:
   p=point(zone.get('position'))
   if p and zone.get('map'):zones[zone['map']].append(p)
  for mapid,pts in zones.items():
   seen=set()
   for idx,p in enumerate(pts):
    if tuple(p) in seen:continue
    seen.add(tuple(p))
    quest_index[mapid].append({**common,'id':f"{o['id']}:zone:{idx}",'pos':p,'alternative':False,'label':f'{typestr} · зона {idx+1}'})
  for loc in o.get('possibleLocations',[]) or []:
   pts=[p for pos in loc.get('positions',[]) if (p:=point(pos))]
   if not loc.get('map'):continue
   for idx,p in enumerate(dict.fromkeys(tuple(p) for p in pts)):
    quest_index[loc['map']].append({**common,'id':f"{o['id']}:item:{idx}",'pos':list(p),'alternative':True,'label':f'{typestr} · вариант {idx+1}/{len(set(tuple(t) for t in pts))}'})
for mid,v in maps.items():
 key=v['normalizedName']; md=meta.get(key,{})
 labels=[{'name':translate(l['text'],mr),'pos':[l['position'][0],0,l['position'][1]]} for l in md.get('labels',[]) if len(l['position'])>=2]
 def landmark(pos):
  return min(labels,key=lambda l:distance(pos,l['pos']))['name'] if labels else ''
 spawns=[]
 for idx,s in enumerate(v.get('spawns',[])):
  if 'player' not in s.get('categories',[]) or 'boss' in s.get('categories',[]):continue
  p=point(s.get('position'))
  if not p:continue
  sides=s.get('sides',[])
  if not set(sides)&{'pmc','all','scav'}:continue
  spawns.append({'id':f's{idx}','pos':p,'sides':sides,'landmark':landmark(p)})
 spawns.sort(key=lambda s:(s['pos'][0],s['pos'][2],s['id']))
 for i,s in enumerate(spawns,1):s['name']=f'S{i:03d}'+(f" · {s['landmark']}" if s['landmark'] else '')
 exits=[]
 for idx,e in enumerate(v.get('extracts',[])):
  p=point(e.get('position'))
  if not p:continue
  name=translate(e.get('name',''),mr) or f'Выход {idx+1}'
  exits.append({'id':f'e{idx}','pos':p,'name':name,'faction':e.get('faction') or 'shared','switch':bool(e.get('switch') or e.get('switches'))})
 hazards=[]
 for h in v.get('hazards',[]):
  outline=[p for pos in h.get('outline',[]) if (p:=point(pos))]
  if len(outline)>=3:hazards.append({'type':h.get('hazardType','hazard'),'outline':outline})
 # Reject grossly out-of-map data rather than place spurious pins.
 if md.get('bounds'):
  a,b,c,d=rotated_bounds(md['bounds'],md.get('coordinateRotation',0))
  margin=max(15,.045*max(c-a,d-b))
  def near_map(p):
   x,y=project(p['pos'],md.get('coordinateRotation',0))
   return a-margin<=x<=c+margin and b-margin<=y<=d+margin
  exits=[e for e in exits if near_map(e)]
 quests=quest_index[mid]
 for q in quests:q['landmark']=landmark(q['pos'])
 svg=(md.get('svgPath') or '').rsplit('/',1)[-1]
 result['maps'].append({'id':mid,'key':key,'name':translate(v['name'],mr),'rotation':md.get('coordinateRotation',v.get('coordinateToCardinalRotation',0)),'bounds':md.get('bounds'),'svgBounds':md.get('svgBounds',md.get('bounds')),'svg':svg,'layer':md.get('svgLayer',''),'author':md.get('author',''),'layers':len(md.get('layers',[])),'wiki':v.get('wiki',''),'url':'https://tarkov.dev/map/'+ md.get('key',key),'spawns':spawns,'exits':exits,'quests':quests,'labels':labels,'hazards':hazards})
Path('map_index.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
for m in result['maps']:print(m['name'],len(m['spawns']),len(m['exits']),len(m['quests']),m['svg'])
