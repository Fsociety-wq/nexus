"""Persist launch failures before dependency checks or compositor startup."""
from __future__ import annotations
import os,sys
from datetime import datetime
from pathlib import Path
from . import config

class Tee:
    def __init__(self,screen,file):self.screen=screen;self.file=file
    def write(self,value):self.screen.write(value);self.file.write(value);self.file.flush();return len(value)
    def flush(self):self.screen.flush();self.file.flush()

def run(main,root):
    if any(flag in sys.argv for flag in ('--check','--dry-run','--help','-h')):return main()
    nested=not any(flag in sys.argv for flag in ('--session','--shell-only'))
    if nested:
        from .session import build_environment
        directory=Path(build_environment(root,True)['NOTHING_SHELL_DEV_HOME'])/'logs'
    else:directory=Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'nothing-shell'
    directory.mkdir(parents=True,exist_ok=True,mode=0o700)
    log_path=directory/(datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.log')
    code=1
    with log_path.open('x') as log:
        log_path.chmod(0o600)
        stdout,stderr=sys.stdout,sys.stderr
        sys.stdout,sys.stderr=Tee(stdout,log),Tee(stderr,log)
        try:
            print('Nothing Shell startup log: '+str(log_path),flush=True)
            code=main(log_path)
            return code
        except SystemExit as exc:
            code=exc.code if isinstance(exc.code,int) else 1
            raise
        except Exception as exc:
            print('Startup failed: '+str(exc),file=sys.stderr,flush=True)
            raise
        finally:
            sys.stdout,sys.stderr=stdout,stderr
            config.atomic_write(directory/'last-start.json',{'exitCode':code,'log':log_path.name,'version':(root/'VERSION').read_text().strip()})
