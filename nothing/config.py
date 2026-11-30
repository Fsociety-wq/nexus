"""Versioned, validated, atomic user configuration for Nothing Shell."""
from __future__ import annotations
import copy
import fcntl
import json
import os
import re
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    'version': 1, 'theme': 'dark', 'accent': '#ef655b', 'panelPosition': 'top',
    'panelHeight': 60, 'animations': 'balanced', 'reducedMotion': False, 'doNotDisturb': False,
    'showPinnedApps': True, 'showDesktopClock': True, 'showPanelDate': True, 'clockFormat': '24h',
    'desktopMotif': 'orbit', 'clockStyle': 'dots', 'iconStyle': 'symbolic', 'roundness': 26,
    'glyphEnabled': False, 'glyphStyle': 'arcs', 'glyphColor': 'white', 'glyphSize': 260, 'glyphOpacity': 55,
    'showMediaWidget': False, 'performance': 'balanced', 'showFocusWidget': False,
    'wallpaper': '', 'wallpaperFit': 'fill', 'wallpaperDim': 25,
    'favorites': ['kitty', 'org.kde.dolphin', 'firefox'], 'recents': [], 'rememberRecents': True,
}
LOCK_TIMEOUT=3.0

class ConfigError(ValueError):
    pass

def config_path() -> Path:
    return Path(os.environ.get('NOTHING_SHELL_CONFIG_HOME') or os.environ.get('NEXUS_CONFIG_HOME') or Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home()/'.config')))/'nothing-shell')/'settings.json'

def validate(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict): raise ConfigError('Settings must be a JSON object.')
    if data.get('version', 1) != 1 or type(data.get('version',1)) is not int:
        raise ConfigError('Unsupported configuration version. This file has been preserved.')
    unknown=set(data)-set(DEFAULTS)
    if unknown: raise ConfigError('Unknown setting: '+', '.join(sorted(unknown)))
    result=copy.deepcopy(DEFAULTS);result.update(data)
    for key,choices in {'glyphStyle': ('arcs','bars','matrix'), 'glyphColor': ('white','accent'), 'performance': ('balanced','eco'), 'theme': ('dark','light'), 'panelPosition': ('top','bottom'), 'animations': ('off','balanced','enhanced'), 'clockFormat': ('24h','12h'), 'desktopMotif': ('orbit','grid','quiet'), 'clockStyle': ('dots','plain'), 'iconStyle': ('dots','symbolic','original'), 'wallpaperFit': ('fill','fit','stretch')}.items():
        if result[key] not in choices: raise ConfigError(f'Invalid {key}.')
    if not isinstance(result['accent'],str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',result['accent']): raise ConfigError('Accent must be #RRGGBB.')
    if type(result['panelHeight']) is not int or not 48<=result['panelHeight']<=80: raise ConfigError('Panel height must be 48–80.')
    if type(result['roundness']) is not int or not 12<=result['roundness']<=32: raise ConfigError('Roundness must be 12–32.')
    if not isinstance(result['wallpaper'],str) or result['wallpaper'] and not re.fullmatch(r'[a-f0-9]{64}\.(png|jpg)',result['wallpaper']): raise ConfigError('Invalid wallpaper cache identifier.')
    if type(result['wallpaperDim']) is not int or not 0<=result['wallpaperDim']<=80: raise ConfigError('Wallpaper dim must be 0–80.')
    for key,low,high in [('glyphSize',140,420),('glyphOpacity',10,80)]:
        if type(result[key]) is not int or not low<=result[key]<=high:raise ConfigError('Invalid '+key+'.')
    for key in ('showMediaWidget','glyphEnabled','showFocusWidget','reducedMotion','rememberRecents','showPinnedApps','showDesktopClock','showPanelDate','doNotDisturb'):
        if type(result[key]) is not bool: raise ConfigError(f'{key} must be boolean.')
    for key,limit in [('favorites',24),('recents',20)]:
        items=result[key]
        if not isinstance(items,list) or len(items)>limit or any(not isinstance(x,str) or not re.fullmatch(r'[\w.+@-]{1,240}',x,re.ASCII) for x in items): raise ConfigError(f'Invalid {key}.')
        result[key]=list(dict.fromkeys(items))
    if not result['rememberRecents']:result['recents']=[]
    return result

def read(path: Path|None=None) -> dict[str, Any]:
    path=path or config_path()
    if not path.exists():
        # Read the previous product's default config without changing it. The next
        # explicit save copies the validated data to the new product directory.
        if path==config_path() and not any(os.environ.get(key) for key in ('NOTHING_SHELL_CONFIG_HOME','NEXUS_CONFIG_HOME')):
            previous=path.parent.with_name('nexus-shell')/path.name
            if previous.exists():return read(previous)
        return copy.deepcopy(DEFAULTS)
    try:
        if path.stat().st_size>65536:raise ConfigError('Settings file exceeds 64 KiB.')
        return validate(json.loads(path.read_text()))
    except (OSError,ValueError,TypeError) as exc:raise ConfigError(f'{path}: {exc}. Use config reset to save a copy and restore defaults.') from exc

def atomic_write(path: Path,data: dict) -> None:
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,name=tempfile.mkstemp(prefix='.settings-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:
            json.dump(data,stream,ensure_ascii=False,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

@contextmanager
def locked(path: Path):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (path.parent/'.settings.lock').open('a') as handle:
        os.chmod(handle.name,0o600)
        deadline=time.monotonic()+LOCK_TIMEOUT
        while True:
            try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if time.monotonic()>=deadline:raise ConfigError('Settings are busy in another process. Try again shortly; no changes were made.')
                time.sleep(.025)
        yield

def change(key: str,value: Any,path: Path|None=None) -> dict:
    path=path or config_path()
    if key not in DEFAULTS or key=='version':raise ConfigError('Unknown or immutable setting: '+key)
    with locked(path):
        data=read(path);data[key]=value;data=validate(data);atomic_write(path,data)
    return data

def recent(app_id: str,path: Path|None=None) -> dict:
    path=path or config_path()
    with locked(path):
        data=read(path)
        if data['rememberRecents']:
            data['recents']=([app_id]+[x for x in data['recents'] if x!=app_id])[:20]
            data=validate(data);atomic_write(path,data)
    return data

def reset(path: Path|None=None) -> dict:
    path=path or config_path()
    with locked(path):
        if path.exists():
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            path.rename(path.with_name('settings.before-reset-'+stamp+'.json'))
        atomic_write(path,DEFAULTS)
    return copy.deepcopy(DEFAULTS)
