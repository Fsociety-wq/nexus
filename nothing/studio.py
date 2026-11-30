"""Launch the shipped customizer as a normal unprivileged application."""
import importlib.util,os,subprocess,sys
from pathlib import Path
from . import config

def open_studio(root:Path):
    script=root/'studio/main.py'
    if not script.is_file():raise RuntimeError('Пакет Студії відсутній. Перевстанови Nothing Shell.')
    if importlib.util.find_spec('PySide6') is None:raise RuntimeError('Для Студії потрібен python-pyside6 (Arch).')
    env=dict(os.environ);env['NOTHING_SHELL_INTEGRATED_STUDIO']='1'
    log=config.config_path().parent/'studio.log';log.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if log.is_symlink():raise RuntimeError('Журнал Студії не може бути посиланням.')
    if log.exists() and log.stat().st_size>1024*1024:
        previous=log.with_suffix('.previous.log')
        if previous.is_symlink():raise RuntimeError('Резервний журнал Студії не може бути посиланням.')
        os.replace(log,previous)
    with log.open('ab') as output:
        os.chmod(log,0o600)
        subprocess.Popen([sys.executable,str(script),'--studio','--hyprland'],cwd=script.parent,env=env,stdin=subprocess.DEVNULL,stdout=output,stderr=output,start_new_session=True)
