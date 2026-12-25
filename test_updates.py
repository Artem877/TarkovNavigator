import unittest,tempfile,sys
from pathlib import Path
from unittest.mock import patch
from update_check import latest_release,latest_tag,version_key
from settings_model import Preferences,startup_command

class UpdatesTests(unittest.TestCase):
    def test_versions(self):
        rows=[{'tag_name':'v1.2.0'},{'tag_name':'v1.10.0','prerelease':True},{'tag_name':'v2.0.0','draft':True},{'tag_name':'other'}]
        self.assertEqual(latest_tag(rows),'v1.10.0')
        self.assertEqual(latest_release(rows,'Artem877/TarkovNavigator',False).tag,'v1.2.0')
        self.assertGreater(version_key('v0.10.0'),version_key('0.9.9'))
    def test_installer(self):
        row={'tag_name':'v0.3.2','body':'<script>unsafe</script>','assets':[{'name':'TarkovNavigator-Setup-v0.3.2.exe','state':'uploaded','browser_download_url':'https://untrusted.invalid/a.exe'}]}
        r=latest_release([row],'Artem877/TarkovNavigator')
        self.assertEqual(r.installer,'https://github.com/Artem877/TarkovNavigator/releases/download/v0.3.2/TarkovNavigator-Setup-v0.3.2.exe')
        self.assertEqual(r.notes,'<script>unsafe</script>')
        row['assets'][0]['state']='new';self.assertFalse(latest_release([row],'Artem877/TarkovNavigator').installer)
    def test_invalid(self):
        for rows in ({},[],[{'tag_name':'../../test'}]):
            with self.assertRaises(ValueError):latest_release(rows,'Artem877/TarkovNavigator')
    def test_preferences_and_frozen_autostart(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';pref=Preferences(p);self.assertTrue(pref['auto_update']);pref.save({'auto_update':False,'skipped_update':'v0.3.2'});self.assertFalse(Preferences(p)['auto_update']);self.assertEqual(Preferences(p)['skipped_update'],'v0.3.2')
        with patch.object(sys,'frozen',True,create=True):
            command=startup_command(exe=Path('C:/Program Files/Tarkov Navigator/TarkovNavigator.exe'));self.assertIn('--autostart',command);self.assertNotIn('launcher.pyw',command)
