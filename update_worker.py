"""Short-lived Windows updater, running from outside the application directory."""
import argparse,ctypes,os,shutil,subprocess,sys,traceback
from pathlib import Path
from update_bundle import apply_transaction,read_manifest,digest,APP

def child_env():
    env=os.environ.copy();env['PYINSTALLER_RESET_ENVIRONMENT']='1';return env

def wait_parent(pid):
    kernel=ctypes.windll.kernel32;kernel.OpenProcess.restype=ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong];kernel.CloseHandle.argtypes=[ctypes.c_void_p]
    h=kernel.OpenProcess(0x00100000,False,pid)
    if not h:return # app already exited; file locks still fail closed
    try:
        if kernel.WaitForSingleObject(h,90000)!=0:raise RuntimeError('Navigator did not close in time')
    finally:kernel.CloseHandle(h)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--work',required=True);p.add_argument('--pid',type=int,required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--archive-sha',required=True);p.add_argument('--no-restart',action='store_true');args=p.parse_args()
    root=Path(args.root).resolve();work=Path(args.work).resolve();log=work/'update.log';exe=root/APP
    def launch():
        if not args.no_restart:subprocess.Popen([str(exe)],cwd=str(root),env=child_env())
    def self_test():
        env=child_env();env['QT_QPA_PLATFORM']='offscreen'
        try:return subprocess.run([str(exe),'--self-test'],cwd=root,env=env,timeout=100).returncode==0
        except (OSError,subprocess.TimeoutExpired):return False
    try:
        wait_parent(args.pid)
        if digest(work/'target.json')!=args.manifest_sha or digest(work/'package.zip')!=args.archive_sha:raise ValueError('Downloaded files changed')
        new=read_manifest(work/'target.json')
        apply_transaction(root,new,work/'package.zip',work,self_test)
        log.write_text('Update applied; self-test passed.\n',encoding='utf-8')
        try:
            import winreg
            keypath=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{B56EA3B7-91C9-4492-8366-494AA16C3721}_is1'
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,keypath,0,winreg.KEY_QUERY_VALUE|winreg.KEY_SET_VALUE) as k:
                location=winreg.QueryValueEx(k,'InstallLocation')[0]
                if Path(location).resolve()==root:winreg.SetValueEx(k,'DisplayVersion',0,winreg.REG_SZ,new['version'])
        except OSError:pass
        launch();(work/'success').touch()
        for name in ('stage','backup'):shutil.rmtree(work/name,ignore_errors=True)
        (work/'package.zip').unlink(missing_ok=True)
        return 0
    except BaseException:
        log.write_text(traceback.format_exc(),encoding='utf-8')
        if not args.no_restart:
            ctypes.windll.user32.MessageBoxW(None,'Обновление не завершено. / Update failed.\nПроверь журнал / See log:\n'+str(log),'Tarkov Navigator',0x10)
            try:launch()
            except OSError:pass
        return 1
if __name__=='__main__':sys.exit(main())
