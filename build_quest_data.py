"""Build a compact quest catalogue from the same API snapshot as map_index.json."""
import json,sys
from pathlib import Path
src=Path(sys.argv[1])
def read(n):return json.loads((src/n).read_text(encoding='utf-8'))['data']
tasks=read('tasks.json')['tasks'];ru=read('tasks_ru.json');en=read('tasks_en.json')
traders=read('traders.json');tr=read('traders_ru.json')
map_index=json.loads(Path('map_index.json').read_text(encoding='utf-8'))
maps={m['id']:m['name'] for m in map_index['maps']}
geo={}
for m in map_index['maps']:
 for q in m['quests']:
  counts=geo.setdefault(q['task'],{});counts[m['id']]=counts.get(m['id'],0)+1
types={'giveItem':'Передать предметы','visit':'Посетить зону','shoot':'Цель по противникам','findItem':'Найти предметы','plantItem':'Разместить предмет','findQuestItem':'Найти квестовый предмет','giveQuestItem':'Передать квестовый предмет','extract':'Эвакуироваться','mark':'Отметить объект','buildWeapon':'Собрать оружие','plantQuestItem':'Разместить квестовый предмет','traderLevel':'Уровень торговца','taskStatus':'Другое задание','useItem':'Использовать предмет','skill':'Навык','sellItem':'Продать предметы','globalVariable':'Доп. условие','experience':'Опыт','traderStanding':'Репутация','dialogue':'Диалог'}
out=[]
for k,t in tasks.items():
 trader=traders.get(t.get('trader'),{});name=ru.get(t['name']) or en.get(t['name']) or t.get('normalizedName',k)
 english=en.get(t['name']) or t.get('normalizedName',k).replace('-',' ')
 obj=t.get('objectives') or [];locs=set(geo.get(k,{}))
 if isinstance(t.get('map'),str) and t['map'] in maps:locs.add(t['map'])
 for o in obj:
  locs.update(m for m in (o.get('maps') or []) if m in maps)
 out.append({'id':k,'ru':name,'en':english,'trader':tr.get(trader.get('name'),'—'),'level':t.get('minPlayerLevel') or 0,'maps':sorted(locs),'geo':geo.get(k,{}),'objectives':[{'type':types.get(o.get('type'),'Доп. условие'),'count':o.get('count'),'optional':bool(o.get('optional'))} for o in obj],'requirements':[r['task'] for r in t.get('taskRequirements',[]) if r.get('task') in tasks],'url':t.get('wikiLink') or ''})
out.sort(key=lambda q:(q['ru'].casefold(),q['en'].casefold()))
Path('quest_index.json').write_text(json.dumps({'version':1,'snapshot':map_index['snapshot'],'mode':map_index['mode'],'maps':maps,'quests':out},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(len(out),'quests;',sum(bool(q['geo']) for q in out),'with map pins;',sum(not q['geo'] for q in out),'without map pins')
