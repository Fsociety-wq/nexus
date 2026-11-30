"""Explicit session environment and bounded cleanup of owned process groups."""
from __future__ import annotations
import os
import shlex
import shutil
import signal
import subprocess
from pathlib import Path
from typing import Mapping


def build_environment(root: Path,nested: bool,environ: Mapping[str,str]|None=None) -> dict[str,str]:
    env=dict(os.environ if environ is None else environ)
    root=root.absolute();env['NOTHING_SHELL_ROOT']=str(root)
    quickshell=shutil.which('quickshell',path=env.get('PATH')) or 'quickshell'
    env['NOTHING_SHELL_QS_COMMAND']=shlex.join([quickshell,'--no-duplicate','-p',str(root)])
    for key,method in [('NOTHING_SHELL_LAUNCHER_COMMAND','launcher'),('NOTHING_SHELL_PREFERENCES_COMMAND','preferences'),('NOTHING_SHELL_DESIGN_COMMAND','style'),('NOTHING_SHELL_SESSION_COMMAND','session'),('NOTHING_SHELL_SHORTCUTS_COMMAND','shortcuts'),('NOTHING_SHELL_WINDOWS_COMMAND','windows'),('NOTHING_SHELL_STIRNER_COMMAND','stirner')]:
        env[key]=shlex.join([quickshell,'ipc','-p',str(root),'call','nothing',method])
    env['NOTHING_SHELL_SERVICES_COMMAND']=shlex.join(['python3',str(root/'scripts/session-services')])
    env['NOTHING_SHELL_LOCK_COMMAND']=shlex.join(['hyprlock','--config',str(root/'session/hyprlock.conf')])
    env['NOTHING_SHELL_RECOVERY_COMMAND']=shlex.join(['python3',str(root/'scripts/restart-shell')])
    env['QT_QUICK_CONTROLS_STYLE']='Basic'
    env['QT_QPA_PLATFORM']='wayland'
    env['XDG_CURRENT_DESKTOP']='Hyprland';env['XDG_SESSION_DESKTOP']='nothing-shell';env['XDG_SESSION_TYPE']='wayland'
    if nested:
        development=Path(env.get('NOTHING_SHELL_DEV_HOME',str(root/'.dev' if os.access(root,os.W_OK) else Path(env.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'nothing-shell/development'))).absolute()
        env['NOTHING_SHELL_DEV_HOME']=str(development);env['NOTHING_SHELL_CONFIG_HOME']=str(development/'config')
        env['NOTHING_SHELL_SESSION_KIND']='nested'
        # Deny seat acquisition; Aquamarine must use its parent Wayland backend.
        env['LIBSEAT_BACKEND']='seatd';env['SEATD_SOCK']='/dev/null'
        for key in ('HYPRLAND_NO_SD_VARS','HYPRLAND_NO_SD_NOTIFY','HYPRLAND_NO_SD_TARGET'):env[key]='1'
        # Do not reuse parent activation/session tokens or single-instance apps.
        for key in ('DBUS_SESSION_BUS_ADDRESS','DBUS_STARTER_ADDRESS','DBUS_STARTER_BUS_TYPE','HYPRLAND_INSTANCE_SIGNATURE','DESKTOP_STARTUP_ID','XDG_ACTIVATION_TOKEN'):
            env.pop(key,None)
    from . import config
    location=Path(env.get('NOTHING_SHELL_CONFIG_HOME') or env.get('NEXUS_CONFIG_HOME') or Path(env.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'nothing-shell')/'settings.json'
    try:appearance=config.read(location)
    except config.ConfigError:appearance=config.DEFAULTS
    from .devices import checked_input,INPUT_DEFAULTS
    try:
        input_file=location.parent/'input.json'
        if input_file.is_symlink() or input_file.exists() and input_file.stat().st_size>4096:raise ValueError('Invalid input settings')
        import json
        input_values=checked_input(json.loads(input_file.read_text())) if input_file.exists() else INPUT_DEFAULTS
    except (OSError,ValueError):input_values=INPUT_DEFAULTS
    from .devices import SWITCHES
    env['NOTHING_SHELL_KB_LAYOUT']=input_values['keyboardLayout']
    env['NOTHING_SHELL_KB_SWITCH']=SWITCHES[input_values['keyboardSwitch']]
    env['NOTHING_SHELL_POINTER_SPEED']=str(input_values['pointerSpeed']/100)
    env['NOTHING_SHELL_NATURAL_SCROLL']='1' if input_values['naturalScroll'] else '0'
    env['NOTHING_SHELL_TAP']='1' if input_values['tapToClick'] else '0'
    env['NOTHING_SHELL_ANIMATIONS']='off' if appearance['reducedMotion'] or appearance['performance']=='eco' else appearance['animations']
    env['NOTHING_SHELL_PERFORMANCE']=appearance['performance']
    env['NOTHING_SHELL_ACCENT']=appearance['accent'][1:]
    env['NOTHING_SHELL_ROUNDNESS']=str(appearance['roundness']//2)
    return env


def stop_group(child: subprocess.Popen,timeout: float=3) -> int|None:
    """Only accepts children started with start_new_session=True by this caller."""
    group=child.pid
    if group in (os.getpid(),os.getpgrp()):raise ValueError('Refusing to signal the caller process group.')
    try:
        if os.getpgid(group)!=group:raise ValueError('Refusing to signal a process that does not own its group.')
    except ProcessLookupError:return child.poll()
    try:os.killpg(group,signal.SIGTERM)
    except ProcessLookupError:return child.poll()
    try:return child.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:os.killpg(group,signal.SIGKILL)
        except ProcessLookupError:pass
        try:return child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:return None
