"""Exercise the actual frozen helper on the already installed Windows CI app."""
import os,sys,subprocess,shutil,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from update_bundle import MANIFEST,HELPER,read_manifest,write_manifest,digest
root=Path(sys.argv[1]);target=read_manifest(root/MANIFEST);old=read_manifest(root/MANIFEST);old['version']='0.3.2'
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp);write_manifest(work/'target.json',target);shutil.copy2(root/HELPER,work/HELPER)
    with zipfile.ZipFile(work/'package.zip','w') as z:z.write(root/'LEGAL.md','LEGAL.md')
    with (root/'LEGAL.md').open('ab') as f:f.write(b'\nSynthetic old version for test\n')
    old['files']['LEGAL.md']={'size':(root/'LEGAL.md').stat().st_size,'sha256':digest(root/'LEGAL.md')};write_manifest(root/MANIFEST,old)
    cmd=[str(work/HELPER),'--root',str(root),'--work',str(work),'--pid','0','--manifest-sha',digest(work/'target.json'),'--archive-sha',digest(work/'package.zip'),'--no-restart']
    result=subprocess.run(cmd,timeout=180)
    if result.returncode:raise RuntimeError((work/'update.log').read_text(encoding='utf-8'))
    assert read_manifest(root/MANIFEST)==target
    assert digest(root/'LEGAL.md')==target['files']['LEGAL.md']['sha256']
print('Installed Windows delta update and startup self-test OK')
