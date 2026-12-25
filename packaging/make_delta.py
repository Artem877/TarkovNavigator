"""Create a delta ZIP from the previous release manifest and current full payload."""
import sys,zipfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from update_bundle import read_manifest,changed,inspect_archive
from update_check import version_key
old,new,full,out=map(Path,sys.argv[1:]);a=read_manifest(old);b=read_manifest(new)
if version_key(a['version'])>=version_key(b['version']):raise ValueError('Invalid baseline')
diff=changed(a,b)
with zipfile.ZipFile(full) as src,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as dst:
    for name in sorted(diff):
        with src.open(name) as f,dst.open(name,'w') as g:shutil.copyfileobj(f,g)
assert inspect_archive(out,b)==diff
if out.stat().st_size>=full.stat().st_size:out.unlink()
