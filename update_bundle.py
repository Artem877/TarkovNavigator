"""Versioned, hashed file bundles and transactional replacement. No Qt dependency."""
import hashlib,json,os,re,shutil,stat,zipfile
from pathlib import Path,PurePosixPath
from update_check import version_key

MANIFEST='update-manifest.json'
APP='TarkovNavigator.exe'
HELPER='TarkovUpdater.exe'
ROOT_FILES={APP,HELPER,'LICENSE','LICENSES.md','LEGAL.md','RIGHTS.md','LICENSE_AUDIT.md','BINARY_LICENSES.md'}
MAX_FILE=512*1024*1024
MAX_TOTAL=2*1024*1024*1024

def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def safe_name(name):
    if not isinstance(name,str) or not name or '\\' in name or ':' in name or len(name)>500:raise ValueError('Unsafe path')
    p=PurePosixPath(name)
    if p.is_absolute() or p.as_posix()!=name or any(x in ('.','..') or x.endswith(('.', ' ')) or any(ord(c)<32 or c in '<>"|?*' for c in x) or re.match(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)',x,re.I) for x in p.parts):raise ValueError('Unsafe path: '+name)
    if len(p.parts)==1 and name not in ROOT_FILES or len(p.parts)>1 and p.parts[0] not in ('_internal','licenses'):raise ValueError('Unmanaged path: '+name)
    return p

def local(root,name):
    p=root
    for part in safe_name(name).parts:
        p=p/part
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)():raise ValueError('Link in managed path: '+name)
    return p

def validate_manifest(data):
    if not isinstance(data,dict) or data.get('schema')!=1:raise ValueError('Unsupported manifest')
    version_key(data.get('version'));files=data.get('files')
    if not isinstance(files,dict) or not files or len(files)>20000 or APP not in files:raise ValueError('Invalid file inventory')
    seen=set();total=0
    for name,row in files.items():
        safe_name(name);folded=name.casefold()
        if folded in seen:raise ValueError('Duplicate Windows path')
        seen.add(folded)
        if not isinstance(row,dict) or not re.fullmatch('[a-f0-9]{64}',str(row.get('sha256',''))) or type(row.get('size')) is not int or not 0<=row['size']<=MAX_FILE:raise ValueError('Invalid file metadata')
        total+=row['size']
    if total>MAX_TOTAL:raise ValueError('Update too large')
    for key in seen:
        if any('/'.join(key.split('/')[:i]) in seen for i in range(1,len(key.split('/')))):raise ValueError('Conflicting file paths')
    return data

def read_manifest(path):return validate_manifest(json.loads(Path(path).read_text(encoding='utf-8')))

def write_manifest(path,data):
    validate_manifest(data);Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')

def matches(path,row):return path.is_file() and path.stat().st_size==row['size'] and digest(path)==row['sha256']

def create_manifest(root,version):
    files={}
    for p in sorted(Path(root).rglob('*')):
        if p.is_file():
            name=p.relative_to(root).as_posix()
            if name==MANIFEST:continue
            safe_name(name);files[name]={'size':p.stat().st_size,'sha256':digest(p)}
    return validate_manifest({'schema':1,'version':version,'files':files})

def changed(old,new):return {name for name,row in new['files'].items() if old['files'].get(name)!=row}

def inspect_archive(archive,new):
    included=set()
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            name=entry.filename;safe_name(name)
            if name in included or name not in new['files'] or entry.is_dir() or stat.S_ISLNK(entry.external_attr>>16):raise ValueError('Unexpected archive entry: '+name)
            row=new['files'][name]
            if entry.file_size!=row['size']:raise ValueError('Archive size mismatch: '+name)
            h=hashlib.sha256();size=0
            with z.open(entry) as f:
                for block in iter(lambda:f.read(1024*1024),b''):
                    size+=len(block)
                    if size>row['size']:raise ValueError('Oversized archive entry')
                    h.update(block)
            if size!=row['size'] or h.hexdigest()!=row['sha256']:raise ValueError('Archive hash mismatch: '+name)
            included.add(name)
    return included

def can_apply(root,new,included):
    return all(name in included or matches(local(root,name),row) for name,row in new['files'].items())

def apply_transaction(root,new,archive,work,verify_start):
    root=Path(root).resolve();work=Path(work).resolve()
    if root==work or root in work.parents or work in root.parents:raise ValueError('Update work directory overlaps app')
    old=read_manifest(root/MANIFEST);validate_manifest(new)
    if version_key(new['version'])<=version_key(old['version']):raise ValueError('Update must be newer')
    old_case={n.casefold():n for n in old['files']}
    if any(n.casefold() in old_case and old_case[n.casefold()]!=n for n in new['files']):raise ValueError('Case-only filename changes unsupported')
    included=inspect_archive(archive,new)
    if not can_apply(root,new,included):raise ValueError('Delta does not match local installation')
    touched=included| (set(old['files'])-set(new['files']))
    stage=work/'stage';backup=work/'backup';stage.mkdir();backup.mkdir()
    # Extract by exact validated path only; archive integrity was checked above.
    with zipfile.ZipFile(archive) as z:
        for name in included:
            dest=local(stage,name);dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(name) as src,dest.open('wb') as dst:shutil.copyfileobj(src,dst)
            if not matches(dest,new['files'][name]):raise ValueError('Staging hash mismatch')
    existing=set()
    for name in touched:
        src=local(root,name)
        if src.exists():
            if not src.is_file() or name not in old['files']:raise ValueError('Refusing to overwrite an unmanaged file: '+name)
            dest=local(backup,name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);existing.add(name)
    shutil.copy2(root/MANIFEST,backup/MANIFEST)
    (work/'journal.json').write_text(json.dumps({'root':str(root),'existing':sorted(existing),'touched':sorted(touched),'old_version':old['version'],'new_version':new['version']}),encoding='utf-8')
    applied=[]
    try:
        for name in sorted(touched):
            dest=local(root,name);applied.append(name)
            if name in included:
                dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_name(dest.name+'.navupdate-tmp')
                if tmp.exists():raise ValueError('Unexpected temporary file')
                try:shutil.copy2(local(stage,name),tmp);os.replace(tmp,dest)
                finally:
                    if tmp.exists():tmp.unlink()
            elif dest.exists():dest.unlink()
        for name,row in new['files'].items():
            if not matches(local(root,name),row):raise ValueError('Installed hash mismatch: '+name)
        write_manifest(root/MANIFEST,new)
        if not verify_start():raise RuntimeError('Updated program failed self-test')
    except BaseException:
        problems=[]
        for name in reversed(applied):
            try:
                dest=local(root,name)
                if name in existing:dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(local(backup,name),dest)
                elif dest.exists():dest.unlink()
            except OSError as e:problems.append(str(e))
        try:shutil.copy2(backup/MANIFEST,root/MANIFEST)
        except OSError as e:problems.append(str(e))
        if problems:raise RuntimeError('Rollback incomplete; recovery backup: '+str(backup)+'; '+'; '.join(problems))
        raise
    return old['version']
