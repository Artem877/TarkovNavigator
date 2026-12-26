"""Rebuild mode-specific factual catalogues from saved Tarkov.dev JSON.
Usage: python build_catalog_modes.py /path/to/sources
Sources: regular files at root, pve/ and pvp-season/ task and localization files.
Shared map backgrounds and geometry are preserved; only objective pins change by mode.
"""
import gzip,json,math,sys,subprocess,tempfile,shutil
from pathlib import Path
from collections import defaultdict
from datetime import date
ROOT=Path(__file__).resolve().parent
SRC=Path(sys.argv[1]).resolve()
BASE=json.loads((ROOT/'map_index.json').read_text(encoding='utf-8'))
MODES=('regular','pve','pvp-season')
TYPES={'visit':'Посетить зону','mark':'Отметить объект','plantItem':'Разместить предмет','plantQuestItem':'Разместить квестовый предмет','findQuestItem':'Найти квестовый предмет','shoot':'Цель в зоне','useItem':'Использовать предмет','findItem':'Найти предмет','extract':'Эвакуироваться'}
def read(path):return json.loads(path.read_text(encoding='utf-8'))['data']
def position(raw):
    try:
        p=[round(float(raw[k]),2) for k in ('x','y','z')]
        return p if all(math.isfinite(x) for x in p) else None
    except (TypeError,KeyError,ValueError):return None
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
def map_data(mode,src):
    maps=json.loads(json.dumps(BASE));maps['mode']=mode
    tasks=read(src/'tasks.json')['tasks'];tr=read(src/'tasks_ru.json');tc=read(SRC/'traders.json');tl=read(SRC/'traders_ru.json')
    result=defaultdict(list)
    for t in tasks.values():
        for o in t.get('objectives',[]):
            typ=TYPES.get(o.get('type'),'Цель на карте')
            common={'task':t['id'],'title':tr.get(t['name'],t.get('normalizedName',t['id'])),'trader':tl.get(tc.get(t.get('trader'),{}).get('name'),'—'),'level':t.get('minPlayerLevel') or 0,'objective':o['id'],'type':typ,'optional':bool(o.get('optional')),'url':t.get('wikiLink') or ''}
            zones=defaultdict(list)
            for z in o.get('zones') or []:
                p=position(z.get('position'))
                if z.get('map') and p:zones[z['map']].append(p)
            for mid,pts in zones.items():
                seen=set()
                for i,p in enumerate(pts):
                    if tuple(p) in seen:continue
                    seen.add(tuple(p));result[mid].append({**common,'id':f"{o['id']}:zone:{i}",'pos':p,'alternative':False,'label':f'{typ} · зона {i+1}'})
            for loc in o.get('possibleLocations') or []:
                pts=list(dict.fromkeys(tuple(p) for x in loc.get('positions',[]) if (p:=position(x))))
                if not loc.get('map'):continue
                for i,p in enumerate(pts):result[loc['map']].append({**common,'id':f"{o['id']}:item:{i}",'pos':list(p),'alternative':True,'label':f'{typ} · вариант {i+1}/{len(pts)}'})
    for m in maps['maps']:
        m['quests']=result[m['id']]
        for q in m['quests']:
            p=q['pos'];q['landmark']=min(m['labels'],key=lambda x:math.hypot(p[0]-x['pos'][0],p[2]-x['pos'][2]))['name'] if m['labels'] else ''
    return maps
def main():
    out=ROOT/'quest_modes';out.mkdir(exist_ok=True)
    for mode in MODES:
        source=SRC if mode=='regular' else SRC/mode
        with tempfile.TemporaryDirectory() as d:
            temp=Path(d);inputs=temp/'inputs';inputs.mkdir()
            for n in ('tasks.json','tasks_ru.json','tasks_en.json'):shutil.copy2(source/n,inputs/n)
            for n in ('items.json','items_ru.json','traders.json','traders_ru.json'):shutil.copy2(SRC/n,inputs/n)
            maps=map_data(mode,source);write(temp/'map_index.json',maps)
            for script in ('build_quest_data.py','build_guides.py'):subprocess.run([sys.executable,str(ROOT/script),str(inputs)],cwd=temp,check=True)
            index=json.loads((temp/'quest_index.json').read_text(encoding='utf-8'));guides=json.loads((temp/'guide_index.json').read_text(encoding='utf-8'))['guides']
            index['snapshot']=str(date.today());index['mode']=mode
            raw=read(inputs/'tasks.json')['tasks']
            for q in index['quests']:
                t=raw[q['id']]
                q['any_location']=not q['maps'] and not any(s.get('location')=='Арена' for s in guides[q['id']]['steps'])
                q['arena']=any(s.get('location')=='Арена' for s in guides[q['id']]['steps'])
                q['any_raid_objective']=any(s.get('location')=='Любая локация' for s in guides[q['id']]['steps'])
            payload={'catalog':index,'guides':guides,'pins':{m['id']:m['quests'] for m in maps['maps']}}
            with gzip.GzipFile(filename=str(out/(mode+'.json.gz')),mode='wb',mtime=0) as f:f.write(json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode())
            print(mode,len(index['quests']),sum(bool(q['geo']) for q in index['quests']))
if __name__=='__main__':main()
