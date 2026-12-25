"""Public release metadata only; never execute downloaded code."""
import re
from dataclasses import dataclass,field

def parse_repo(value):
    s=value.strip().rstrip('/')
    if s.startswith('https://github.com/'):s=s[len('https://github.com/'):]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}',s):raise ValueError('owner/repository')
    return s

def version_key(value):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',str(value),re.I)
    if not m:raise ValueError('Expected vX.Y.Z')
    return tuple(map(int,m.groups()))

@dataclass(frozen=True)
class Release:
    tag: str
    notes: str
    installer: str
    url: str
    beta: bool
    assets: dict=field(default_factory=dict)

def latest_release(releases,repo,include_beta=True):
    repo=parse_repo(repo)
    if not isinstance(releases,list):raise ValueError('Invalid response')
    candidates=[]
    for r in releases:
        if not isinstance(r,dict) or r.get('draft') or (r.get('prerelease') and not include_beta):continue
        try:key=version_key(r.get('tag_name'))
        except ValueError:continue
        tag=r['tag_name'];version='.'.join(map(str,key));base=f'https://github.com/{repo}/releases/'
        filename=f'TarkovNavigator-Setup-v{version}.exe'
        assets=r.get('assets') or []
        installer=base+f'download/{tag}/{filename}' if isinstance(assets,list) and any(isinstance(a,dict) and a.get('name')==filename and a.get('state')=='uploaded' for a in assets) else ''
        safe_assets={a['name']:{'size':a.get('size'), 'digest':a.get('digest')} for a in assets if isinstance(a,dict) and isinstance(a.get('name'),str) and a.get('state')=='uploaded'} if isinstance(assets,list) else {}
        notes=r.get('body') or ''
        candidates.append((key,Release(tag,str(notes)[:5000],installer,base+'tag/'+tag,bool(r.get('prerelease')),safe_assets)))
    if not candidates:raise ValueError('No published version tags')
    return max(candidates,key=lambda x:x[0])[1]

def latest_tag(releases):
    return latest_release(releases,'Artem877/TarkovNavigator').tag
