import tempfile,unittest,zipfile,hashlib
from pathlib import Path
from update_bundle import create_manifest,write_manifest,read_manifest,apply_transaction,inspect_archive,MANIFEST,APP,validate_manifest,changed
from update_download import checksums

class BundleTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name);self.root=self.base/'app';self.root.mkdir();self.work=self.base/'work';self.work.mkdir();self.newdir=self.base/'new';self.newdir.mkdir()
        for path,files in ((self.root,{APP:b'old','_internal/keep.dll':b'same','_internal/obsolete.dll':b'old plugin'}),(self.newdir,{APP:b'new','_internal/keep.dll':b'same','_internal/add.dll':b'add'})):
            for k,v in files.items():p=path/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
        self.old=create_manifest(self.root,'0.3.3');write_manifest(self.root/MANIFEST,self.old);self.new=create_manifest(self.newdir,'0.3.4')
        (self.root/'unins000.dat').write_bytes(b'preserve');self.archive=self.base/'delta.zip'
        with zipfile.ZipFile(self.archive,'w') as z:
            for name in changed(self.old,self.new):z.write(self.newdir/name,name)
    def tearDown(self):self.temp.cleanup()
    def test_apply_delta(self):
        self.assertEqual(changed(self.old,self.new),{APP,'_internal/add.dll'})
        apply_transaction(self.root,self.new,self.archive,self.work,lambda:True)
        self.assertEqual(read_manifest(self.root/MANIFEST),self.new);self.assertEqual((self.root/APP).read_bytes(),b'new');self.assertFalse((self.root/'_internal/obsolete.dll').exists());self.assertEqual((self.root/'unins000.dat').read_bytes(),b'preserve')
    def test_rollback_on_failed_start(self):
        with self.assertRaises(RuntimeError):apply_transaction(self.root,self.new,self.archive,self.work,lambda:False)
        self.assertEqual(read_manifest(self.root/MANIFEST),self.old);self.assertEqual((self.root/APP).read_bytes(),b'old');self.assertTrue((self.root/'_internal/obsolete.dll').is_file());self.assertFalse((self.root/'_internal/add.dll').exists())
    def test_corrupted_delta(self):
        (self.root/'_internal/keep.dll').write_bytes(b'bad')
        with self.assertRaises(ValueError):apply_transaction(self.root,self.new,self.archive,self.work,lambda:True)
        self.assertEqual((self.root/APP).read_bytes(),b'old')
    def test_bad_archive(self):
        with zipfile.ZipFile(self.archive,'a') as z:z.writestr('../outside.exe',b'no')
        with self.assertRaises(ValueError):inspect_archive(self.archive,self.new)
    def test_reserved_paths(self):
        for bad in ['../bad','_internal/C:/bad','_internal/CON.dll','unins000.exe','_internal/a/../b','_internal/a.','_internal/a\\b']:
            data={'schema':1,'version':'0.3.4','files':{APP:self.new['files'][APP],bad:self.new['files'][APP]}}
            with self.assertRaises(ValueError):validate_manifest(data)
    def test_hash_mismatch(self):
        with zipfile.ZipFile(self.archive,'w') as z:z.writestr(APP,b'bad')
        with self.assertRaises(ValueError):inspect_archive(self.archive,self.new)
