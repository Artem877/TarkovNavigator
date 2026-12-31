"""Build a replaceable, onedir Windows application, with bundled runtime notices."""
import sys,subprocess,shutil,importlib.metadata as md
from pathlib import Path
import PySide6
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from update_bundle import create_manifest,write_manifest,MANIFEST
from settings_model import VERSION
from audit_runtime import trim_and_verify,collect_sources,manifest
from PySide6.QtCore import qVersion
ROOT=Path(__file__).resolve().parents[1]

def main():
    if sys.platform!='win32':raise SystemExit('Windows x64 only')
    command=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--noupx','--name','TarkovNavigator','--icon',str(ROOT/'assets/navigator.ico'),'--exclude-module','tkinter']
    for name in ('assets','maps','docs/screenshots','quest_modes','map_index.json','translations_en.json','verified_guides.json','landmark_catalog.json','windows_ocr.ps1','LICENSES.md','MAPS.md'):
        path=ROOT/name;command+=['--add-data',f'{path}{__import__("os").pathsep}{name if path.is_dir() else "."}']
    subprocess.run(command+[str(ROOT/'app.py')],cwd=ROOT,check=True)
    app=ROOT/'dist/TarkovNavigator';removed=trim_and_verify(app);notices=app/'licenses';notices.mkdir(exist_ok=True)
    shutil.copytree(ROOT/"packaging/licenses",notices,dirs_exist_ok=True)
    packages=['PySide6','PySide6_Essentials','PySide6_Addons','shiboken6','pyinstaller','pyinstaller-hooks-contrib','PySide6_Pdf','PySide6_WebEngine','altgraph','packaging','pefile','pywin32-ctypes']
    versions=[]
    for name in packages:
        try:dist=md.distribution(name)
        except md.PackageNotFoundError:continue
        versions.append(f'{name} {dist.version}')
        for item in dist.files or []:
            if '.dist-info/' not in str(item).replace('\\','/'):continue
            if not any(x in str(item).lower() for x in ('license','copying','notice')):continue
            src=Path(dist.locate_file(item));dest=notices/name/Path(item).name
            if src.is_file():dest.parent.mkdir(exist_ok=True);shutil.copy2(src,dest)
    for item in (Path(PySide6.__file__).parent/'LICENSES',):
        if item.is_dir():shutil.copytree(item,notices/'Qt',dirs_exist_ok=True)
    pylicense=Path(sys.base_prefix)/'LICENSE.txt'
    if pylicense.is_file():shutil.copy2(pylicense,notices/'Python-LICENSE.txt')
    shutil.copy2(ROOT/'LICENSES.md',app/'LICENSES.md');shutil.copy2(ROOT/'packaging/BINARY_LICENSES.md',app/'BINARY_LICENSES.md')
    v=qVersion();family='.'.join(v.split('.')[:2]);pyside=PySide6.__version__;pf='.'.join(pyside.split('.')[:2]);(notices/'runtime-versions.txt').write_text('\n'.join([f'Python {sys.version}',f'Qt {v}',*versions,f'Qt corresponding upstream source: https://download.qt.io/official_releases/qt/{family}/{v}/single/',f'Qt for Python corresponding upstream source: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-{pyside}-src/',f'Python source: https://www.python.org/downloads/release/python-{sys.version_info.major}{sys.version_info.minor}{sys.version_info.micro}/','PyInstaller: https://github.com/pyinstaller/pyinstaller/releases'])+'\n',encoding='utf-8')
    for name in ('LICENSE','LEGAL.md','RIGHTS.md','LICENSES.md'):
        shutil.copy2(ROOT/name,app/name)
    shutil.copy2(ROOT/'docs/LICENSE_AUDIT.md',app/'LICENSE_AUDIT.md')
    release=ROOT/'release-build';collect_sources(app,release,v,pyside)
    # Independent helper: no Qt, copied outside install directory before replacement.
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--noupx','--name','TarkovUpdater',str(ROOT/'update_worker.py')],cwd=ROOT,check=True)
    shutil.copy2(ROOT/'dist/TarkovUpdater.exe',app/'TarkovUpdater.exe')
    inventory=manifest(app,removed);(app/'licenses'/'runtime-manifest.json').write_text(inventory,encoding='utf-8');(release/'THIRD_PARTY_MANIFEST.json').write_text(inventory,encoding='utf-8')
    data=create_manifest(app,VERSION);write_manifest(app/MANIFEST,data);write_manifest(release/f'TarkovNavigator-Manifest-v{VERSION}.json',data)
    import zipfile
    with zipfile.ZipFile(release/f'TarkovNavigator-Update-v{VERSION}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in data['files']:z.write(app/name,name)
    # Qt uses shared DLLs inside _internal; do not make a single self-extracting executable.
    assert (app/'TarkovNavigator.exe').is_file()
if __name__=='__main__':main()
