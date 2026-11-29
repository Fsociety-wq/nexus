"""Capability-checked logind actions and compositor-local session actions."""
from __future__ import annotations
import os,shutil,subprocess
from pathlib import Path

METHODS={'suspend':('CanSuspend','Suspend'),'reboot':('CanReboot','Reboot'),'poweroff':('CanPowerOff','PowerOff')}

def logind(method: str,*arguments: str) -> str:
    executable=shutil.which('gdbus')
    if not executable:raise RuntimeError('gdbus is unavailable.')
    try:
        result=subprocess.run([executable,'call','--system','--dest','org.freedesktop.login1','--object-path','/org/freedesktop/login1','--method','org.freedesktop.login1.Manager.'+method,*arguments],capture_output=True,text=True,timeout=3 if method.startswith('Can') else 120)
    except subprocess.TimeoutExpired as exc:raise RuntimeError('logind did not respond before the timeout.') from exc
    if result.returncode:raise RuntimeError(result.stderr.strip()[:300] or 'logind rejected this action.')
    return result.stdout.strip()

def capabilities() -> dict:
    owned=bool(os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'))
    standalone=owned and os.environ.get('NOTHING_SHELL_SESSION_KIND')=='standalone'
    result={'nested':not standalone,'logout':owned,'lock':owned and bool(shutil.which('hyprlock')),'suspend':False,'reboot':False,'poweroff':False}
    if standalone:
        for action,(check,_) in METHODS.items():
            if action=='suspend':continue  # Secure lock-before-sleep handoff is not verified in v0.1.
            try:result[action]=logind(check).strip("() ,\n'") in ('yes','challenge')
            except RuntimeError:pass
    return result

def perform(action: str,root: Path,*,confirmed: bool=False) -> None:
    if os.geteuid()==0:raise RuntimeError('Session actions must not run as root.')
    if action not in ('lock','logout',*METHODS):raise ValueError('Unknown session action.')
    if not capabilities().get(action):raise RuntimeError('This action is unavailable in this session. Power actions are disabled in nested tests.')
    if action in ('logout','reboot','poweroff') and not confirmed:raise ValueError('Explicit confirmation is required.')
    if action=='lock':
        subprocess.Popen(['hyprlock','--config',str(root/'session/hyprlock.conf')],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    elif action=='logout':
        p=subprocess.run(['hyprctl','dispatch','hl.dsp.exit()'],capture_output=True,text=True,timeout=5)
        if p.returncode:raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    else:logind(METHODS[action][1],'true')  # Request normal interactive polkit authorization.
