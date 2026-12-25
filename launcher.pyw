"""Windowed Windows launch, with a persistent startup traceback on failure."""
import os,sys,traceback
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
try:
    from app import main
    main()
except Exception:
    path=Path(__file__).with_name('startup_error.log')
    path.write_text(traceback.format_exc(),encoding='utf-8')
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,'Ошибка запуска. Подробности: '+str(path),'Tarkov Navigator',0x10)
    except Exception:pass
