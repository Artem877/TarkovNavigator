"""Local preferences and explicit, per-user Windows startup registration."""
import json,sys,subprocess,zipfile
from pathlib import Path
DEFAULTS={'language':'ru','tray':False,'close_to_tray':False,'minimize_to_tray':False,'start_hidden':False,'remember_window':True,'start_view':'quests','geometry':'','tutorial_seen':False,'game_mode':'regular'}
VERSION='0.3.10'  # Quest guide and landmark gallery release
OFFICIAL_REPO='Artem877/TarkovNavigator'
SHORTCUT_DEFAULTS={'maps':'Ctrl+M','tree':'Ctrl+T','import':'Ctrl+I','search':'Ctrl+F','card':'Ctrl+K'}
DEFAULTS.update({'opacity':100,'scale':100,'pin_cards':False,'release_repo':OFFICIAL_REPO,'auto_update':True,'include_beta':True,'skipped_update':'',**{'key_'+k:v for k,v in SHORTCUT_DEFAULTS.items()}})
RUN_KEY=r'Software\Microsoft\Windows\CurrentVersion\Run'
RUN_NAME='TarkovNavigator'

class Preferences:
    def __init__(self,path):
        self.path=Path(path);self.values=dict(DEFAULTS);self.warning=''
        if self.path.is_file():
            try:
                raw=json.loads(self.path.read_text(encoding='utf-8'))
                if not isinstance(raw,dict):raise ValueError('settings must be an object')
                for k,v in DEFAULTS.items():
                    val=raw.get(k,v)
                    if type(val)==type(v):self.values[k]=val
                self.values['language']=self.values['language'] if self.values['language'] in ('ru','en') else 'ru'
                self.values['start_view']=self.values['start_view'] if self.values['start_view'] in ('quests','maps') else 'quests'
                self.normalize(self.values)
            except (OSError,ValueError,TypeError) as e:self.warning=str(e)
    @staticmethod
    def normalize(values):
        from catalog_data import valid_mode
        values['game_mode']=valid_mode(values['game_mode'])
        values['opacity']=max(60,min(100,values['opacity']))
        values['scale']=max(80,min(125,values['scale']))
        if not values['tray']:
            for k in ('close_to_tray','minimize_to_tray','start_hidden'):values[k]=False
        if not values['remember_window']:values['geometry']=''
    def save(self,changes):
        updated={**self.values,**{k:v for k,v in changes.items() if k in DEFAULTS}}
        self.normalize(updated)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix('.tmp');tmp.write_text(json.dumps(updated,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(self.path)
        self.values=updated
    def __getitem__(self,key):return self.values[key]

def startup_command(base=None,exe=None):
    base=Path(base or Path(__file__).resolve().parent);exe=Path(exe or sys.executable)
    if getattr(sys,'frozen',False):return subprocess.list2cmdline([str(exe),'--autostart'])
    if exe.name.lower()=='python.exe' and exe.with_name('pythonw.exe').is_file():exe=exe.with_name('pythonw.exe')
    return subprocess.list2cmdline([str(exe),str(base/'launcher.pyw'),'--autostart'])

class WindowsStartup:
    @property
    def supported(self):return sys.platform=='win32'
    def current(self):
        if not self.supported:return None
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN_KEY) as key:return winreg.QueryValueEx(key,RUN_NAME)[0]
        except FileNotFoundError:return None
    def set(self,enabled):
        if not self.supported:raise OSError('Windows only')
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,RUN_KEY,0,winreg.KEY_SET_VALUE) as key:
            if enabled:winreg.SetValueEx(key,RUN_NAME,0,winreg.REG_SZ,startup_command())
            else:
                try:winreg.DeleteValue(key,RUN_NAME)
                except FileNotFoundError:pass

def make_backup(destination,profile):
    """Only local game-helper progress, never screenshots or stash data."""
    profile=Path(profile);destination=Path(destination)
    from catalog_data import MODES,progress_name
    from untar_profile import QUEST_FILE,RAID_FILE
    names=[progress_name(stem,mode) for mode in MODES for stem in ('quest_status','raid_progress')]+[QUEST_FILE,RAID_FILE]
    files=[profile/n for n in names if (profile/n).is_file()]
    if not files:return 0
    tmp=destination.with_name(destination.name+'.tmp')
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for f in files:z.write(f,f.name)
        tmp.replace(destination)
    finally:
        if tmp.exists():tmp.unlink()
    return len(files)
