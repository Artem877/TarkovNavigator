"""Lazy offline mode-specific quest facts. No polling, game access or external requests."""
from functools import lru_cache
import gzip,json
from pathlib import Path
BASE=Path(__file__).resolve().parent
MODES={'regular':'PvP','pve':'PvE','pvp-season':'PvP · Seasonal'}
def valid_mode(mode):return mode if mode in MODES else 'regular'
def progress_name(stem,mode):return stem+('' if valid_mode(mode)=='regular' else '_'+mode)+'.json'
@lru_cache(maxsize=1)
def catalogue(mode='regular'):
    mode=valid_mode(mode)
    with gzip.open(BASE/'quest_modes'/(mode+'.json.gz'),'rt',encoding='utf-8') as f:return json.load(f)
@lru_cache(maxsize=1)
def maps_for(mode='regular'):
    mode=valid_mode(mode);data=json.loads((BASE/'map_index.json').read_text(encoding='utf-8'))
    snapshot=catalogue(mode);pins=snapshot['pins']
    if pins is not None:
        data['maps']=[{**m,'quests':pins.get(m['id'],[])} for m in data['maps']]
    data['mode']=mode;data['snapshot']=snapshot['catalog']['snapshot']
    return data
