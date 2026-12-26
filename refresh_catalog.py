"""Maintainer utility. Refresh offline snapshots without touching game files or user progress."""
import json,subprocess,sys,tempfile
from pathlib import Path
from urllib.request import urlopen,Request
ROOT=Path(__file__).resolve().parent
def download(mode,name,target):
    url=f'https://json.tarkov.dev/{mode}/{name}'
    with urlopen(Request(url,headers={'User-Agent':'TarkovNavigator-catalog-refresh/1.0'}),timeout=60) as response:
        data=response.read(60*1024*1024+1)
    if len(data)>60*1024*1024:raise ValueError('Unexpected response size')
    parsed=json.loads(data)
    if not isinstance(parsed.get('data'),dict):raise ValueError('Invalid data: '+url)
    if name=='tasks' and not parsed['data'].get('tasks'):raise ValueError('Empty task catalogue: '+url)
    target.write_bytes(data)
    print(mode,name,'OK',flush=True)
def main():
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)
        for mode in ('regular','pve','pvp-season'):
            folder=src if mode=='regular' else src/mode;folder.mkdir(exist_ok=True)
            names=['tasks','tasks_ru','tasks_en']
            if mode=='regular':names+=['items','items_ru','traders','traders_ru']
            for name in names:download(mode,name,folder/(name+'.json'))
        subprocess.run([sys.executable,str(ROOT/'build_catalog_modes.py'),str(src)],cwd=ROOT,check=True)
if __name__=='__main__':main()
