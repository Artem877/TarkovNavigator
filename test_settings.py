import tempfile,unittest,json,zipfile,sys
from pathlib import Path
from unittest.mock import patch,MagicMock
from settings_model import Preferences,DEFAULTS,WindowsStartup,make_backup,startup_command,RUN_NAME
from i18n import set_language,tr,quest_name

class TestSettings(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';a=Preferences(p)
            self.assertEqual(a.values,DEFAULTS)
            a.save(dict(language='en',tray=True,close_to_tray=True,start_view='maps',geometry='abc'))
            b=Preferences(p);self.assertEqual(b['language'],'en');self.assertTrue(b['close_to_tray'])
            b.save({'tray':False,'remember_window':False})
            c=Preferences(p);self.assertFalse(c['close_to_tray']);self.assertEqual(c['geometry'],'')
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text('broken')
            a=Preferences(p);self.assertTrue(a.warning);self.assertEqual(a.values,DEFAULTS)
            p.write_text(json.dumps({'language':'xx','tray':'yes','start_view':'bad'}))
            self.assertEqual(Preferences(p).values,DEFAULTS)
    def test_registry(self):
        fake=MagicMock()
        key=fake.CreateKeyEx.return_value.__enter__.return_value
        with patch.object(sys,'platform','win32'),patch.dict(sys.modules,{'winreg':fake}):
            s=WindowsStartup();s.set(True)
            fake.SetValueEx.assert_called_once_with(key,RUN_NAME,0,fake.REG_SZ,startup_command())
            s.set(False);fake.DeleteValue.assert_called_once_with(key,RUN_NAME)
        self.assertIn('--autostart',startup_command(Path('/some folder'),Path('/some python/pythonw.exe')))
        self.assertIn('"/some folder/launcher.pyw"',startup_command(Path('/some folder'),Path('/some python/pythonw.exe')))
    def test_backup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);z=p/'backup.zip'
            self.assertEqual(make_backup(z,p),0);self.assertFalse(z.exists())
            for name in ['quest_status.json','raid_progress.json','settings.json']:(p/name).write_text('{}')
            self.assertEqual(make_backup(z,p),2)
            with zipfile.ZipFile(z) as f:self.assertEqual(set(f.namelist()),{'quest_status.json','raid_progress.json'});self.assertIsNone(f.testzip())
    def test_language(self):
        try:
            set_language('en');self.assertEqual(tr('Настройки'),'Settings');self.assertEqual(quest_name({'ru':'Проверка','en':'Test'}),'Test')
            set_language('ru');self.assertEqual(tr('Настройки'),'Настройки')
        finally:set_language('ru')
if __name__=='__main__':unittest.main()
