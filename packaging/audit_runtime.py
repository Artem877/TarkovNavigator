"""Trim unused native Qt plugins and write a reproducible binary inventory.
Executed only for the Windows onedir build. This is not a legal certification.
"""
import hashlib,json,importlib.metadata as md,tarfile,urllib.request,shutil
from pathlib import Path,PurePosixPath

ALLOWED_QT={f'qt6{x}.dll' for x in ('core','gui','widgets','network','svg','svgwidgets','opengl','openglwidgets','dbus')}
ALLOWED_PLUGINS={
    'platforms':{'qwindows.dll','qoffscreen.dll','qminimal.dll'},
    'imageformats':{'qjpeg.dll','qico.dll','qgif.dll','qsvg.dll','qwebp.dll'},
    'tls':{'qschannelbackend.dll','qcertonlybackend.dll'},
}

def trim_and_verify(app):
    import pefile
    root=app/'_internal'/'PySide6'
    assert root.is_dir(), 'Missing PySide6 runtime'
    removed=[]
    for path in root.rglob('*.dll'):
        name=path.name.lower();parts=path.relative_to(root).parts
        if name.startswith('qt6') and name not in ALLOWED_QT or ('plugins' in parts and name not in ALLOWED_PLUGINS.get(path.parent.name.lower(),set())):
            removed.append(path.relative_to(app).as_posix());path.unlink()
    native=[p for p in app.rglob('*') if p.is_file() and p.suffix.lower() in ('.dll','.pyd','.exe')]
    names={p.name.lower() for p in native}
    for p in native:
        pe=pefile.PE(str(p),fast_load=True)
        try:
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT']])
            for entry in getattr(pe,'DIRECTORY_ENTRY_IMPORT',[])+getattr(pe,'DIRECTORY_ENTRY_DELAY_IMPORT',[]):
                target=entry.dll.decode('ascii',errors='replace').lower()
                if target.startswith('qt6') and target not in names:raise RuntimeError(f'{p.name} requires removed Qt module {target}')
        finally:pe.close()
    assert not any('virtualkeyboard' in p.name.lower() or p.name.lower()=='qpdf.dll' for p in native),'Unexpected unused GPL-only keyboard/PDF plugin'
    return sorted(removed)

def collect_sources(app,out,qt_version,pyside_version):
    """Publish optional matching upstream source archives and extract attribution texts.
    Source archives are release assets, not installed or automatically downloaded by users.
    """
    out.mkdir(parents=True,exist_ok=True);target=app/'licenses'/'upstream-attributions';target.mkdir(parents=True,exist_ok=True)
    family='.'.join(qt_version.split('.')[:2]);base=f'https://download.qt.io/official_releases/qt/{family}/{qt_version}/submodules/'
    modules=('qtbase','qtsvg','qtimageformats','qttranslations')
    urls=[base+f'{m}-everywhere-src-{qt_version}.tar.xz' for m in modules]
    urls.append(f'https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-{pyside_version}-src/pyside-setup-everywhere-src-{pyside_version}.tar.xz')
    rows=[]
    for url in urls:
        name=url.rsplit('/',1)[1];dest=out/name;print('Downloading matching source:',url,flush=True)
        with urllib.request.urlopen(url,timeout=120) as response,dest.open('wb') as f:shutil.copyfileobj(response,f)
        # Never extract executable/source paths from archives; copy notice files only.
        with tarfile.open(dest,'r:xz') as tar:
            for member in tar:
                if not member.isfile() or member.size>4_000_000:continue
                rel=PurePosixPath(member.name);leaf=rel.name.lower()
                if rel.is_absolute() or '..' in rel.parts:continue
                if not (leaf.startswith(('license','copying','copyright','notice','qt_attribution')) or 'LICENSES' in rel.parts or leaf.endswith(('.license','.spdx'))):continue
                source=tar.extractfile(member)
                if source is not None:
                    file=target.joinpath(*rel.parts);file.parent.mkdir(parents=True,exist_ok=True)
                    with file.open('wb') as f:shutil.copyfileobj(source,f)
        rows.append((name,url))
    text='# Corresponding upstream source archives\n\nOptional release assets accompanying the Windows binary, downloaded from the official upstream archives. No modifications to Qt or PySide6 source are made in Navigator. See the upstream notices and actual module inventory.\n\n'+'\n'.join(f'- [{name}]({url})' for name,url in rows)+'\n'
    (app/'licenses'/'SOURCE_ARCHIVES.md').write_text(text,encoding='utf-8');(out/'THIRD_PARTY_SOURCES.md').write_text(text,encoding='utf-8')

def manifest(app,removed):
    ownership={};packages=[]
    for d in md.distributions():
        name=d.metadata.get('Name','unknown');version=d.version
        packages.append({'name':name,'version':version,'license_expression':d.metadata.get('License-Expression'),'license_classifiers':[c for c in d.metadata.get_all('Classifier',[]) if c.startswith('License ::')]})
        for entry in d.files or []:
            if Path(entry).suffix.lower() in ('.dll','.pyd','.exe'):
                ownership.setdefault(Path(entry).name.lower(),set()).add(f'{name}=={version}')
    files=[]
    for p in sorted(app.rglob('*')):
        if p.is_file():
            with p.open('rb') as f:checksum=hashlib.file_digest(f,'sha256').hexdigest()
            files.append({'path':p.relative_to(app).as_posix(),'bytes':p.stat().st_size,'sha256':checksum,'package_name_candidates':sorted(ownership.get(p.name.lower(),set()))})
    result={'scope':'actual onedir files before installer compilation; package candidates match basename only, not a license grant','removed_unused_plugins_and_dlls':removed,'build_environment_packages':sorted(packages,key=lambda x:x['name'].lower()),'files':files}
    return json.dumps(result,ensure_ascii=False,indent=2)
