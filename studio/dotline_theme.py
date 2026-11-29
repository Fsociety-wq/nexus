"""Install only our bundled, original Dotline assets into user data."""
import configparser
import hashlib
import json
import shutil
import uuid
from pathlib import Path
from PySide6.QtCore import QStandardPaths

PACKAGE='local.seasonal.dotline'
ASSETS=Path(__file__).with_name('assets')/'dotline'
COMPONENTS=[Path('color-schemes/SeasonalDotline.colors'),Path('plasma/look-and-feel')/PACKAGE,
    Path('plasma/desktoptheme/seasonal-dotline'),Path('icons/seasonal-dotline'),Path('wallpapers')/PACKAGE,Path('kwin/effects/seasonal-dotline-motion')]


def palette_keys():
    cfg=configparser.ConfigParser(interpolation=None);cfg.optionxform=str
    cfg.read(ASSETS/'color-schemes/SeasonalDotline.colors')
    return [('kdeglobals',section,key) for section in cfg.sections() for key in cfg[section]
        if section.startswith(('Colors:','ColorEffects:')) or section=='WM']


def digest(path):
    if path.is_symlink():raise ValueError('Компонент Dotline містить символічне посилання: '+str(path))
    if not path.exists():return None
    values=sorted(path.rglob('*')) if path.is_dir() else [path]
    result=hashlib.sha256()
    for item in values:
        if item.is_symlink():raise ValueError('Символічне посилання в компоненті Dotline: '+str(item))
        if item.is_file():result.update(str(item.relative_to(path) if path.is_dir() else '').encode()+b'\0'+item.read_bytes())
    return result.hexdigest()


def install(data_root=None):
    root=Path(data_root or QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)).absolute()
    # Check every target before mutating any components.
    changed=[]
    for relative in COMPONENTS:
        target=root/relative
        for parent in [target,*target.parents]:
            if parent.is_symlink():raise ValueError('Папка компонента є посиланням: '+str(parent))
            if parent==root:break
        if digest(ASSETS/relative)!=digest(target):changed.append(relative)
    backup=root/'seasonal-overlay/dotline-asset-backups'/uuid.uuid4().hex
    completed=[];staged=[]
    try:
        for relative in changed:
            target=root/relative;source=ASSETS/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            temp=target.with_name('.dotline-'+uuid.uuid4().hex)
            staged.append(temp)
            if source.is_dir():shutil.copytree(source,temp)
            else:shutil.copy2(source,temp)
            previous=backup/relative
            if target.exists():
                previous.parent.mkdir(parents=True,exist_ok=True)
                target.rename(previous)
            completed.append((target,previous))
            temp.rename(target)
    except OSError:
        for target,previous in reversed(completed):
            if target.is_dir():shutil.rmtree(target)
            elif target.exists():target.unlink()
            if previous.exists():previous.rename(target)
        raise
    finally:
        for temp in staged:
            if temp.is_dir():shutil.rmtree(temp)
            elif temp.exists():temp.unlink()
    return root


def wallpaper_path(data_root):
    return Path(data_root)/'wallpapers'/PACKAGE/'contents/images/3840x2160.png'
