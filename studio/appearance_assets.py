"""Discover installed KDE assets and import user-selected font/icon files."""
import argparse
import configparser
import hashlib
import json
import os
import shutil
import uuid
from pathlib import Path
from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QIcon, QRawFont


def data_locations():
    return [Path(p) for p in QStandardPaths.standardLocations(QStandardPaths.StandardLocation.GenericDataLocation)]


def installed_themes():
    found={}
    for base in data_locations():
        directory=base/'plasma/look-and-feel'
        if not directory.is_dir():continue
        for path in sorted(directory.iterdir()):
            try:
                meta=json.loads((path/'metadata.json').read_text())
                package=meta['KPlugin'].get('Id',path.name)
                found.setdefault(package,dict(name=meta['KPlugin'].get('Name',package),path=path))
            except (OSError,ValueError,KeyError,TypeError):continue
    return found


def read_index(path):
    cfg=configparser.ConfigParser(interpolation=None,strict=False)
    cfg.read(path,encoding='utf-8')
    return cfg


def installed_icons():
    found={}
    bases=[base/'icons' for base in data_locations()]+[Path.home()/'.icons']
    for directory in bases:
        if not directory.is_dir():continue
        for path in sorted(directory.iterdir()):
            try:
                cfg=read_index(path/'index.theme')
                if not cfg.has_section('Icon Theme'):continue
                if (path/'cursors').is_dir() and not cfg.get('Icon Theme','Directories',fallback=''):continue
                found.setdefault(path.name,dict(name=cfg.get('Icon Theme','Name',fallback=path.name),path=path,
                    inherits=[v.strip() for v in cfg.get('Icon Theme','Inherits',fallback='').split(',') if v.strip()]))
            except (OSError,configparser.Error,UnicodeError):continue
    return found


def theme_icon(theme,name,inventory=None,seen=None):
    inventory=inventory if inventory is not None else installed_icons()
    seen=set() if seen is None else seen
    if theme in seen or theme not in inventory:return QIcon()
    seen.add(theme)
    path=inventory[theme]['path']
    try:
        cfg=read_index(path/'index.theme')
        dirs=[p.strip() for p in cfg.get('Icon Theme','Directories',fallback='').split(',') if p.strip()]
        dirs.sort(key=lambda p:(0 if 'scalable' in p else 1 if any(s in p for s in ['48','64','32']) else 2,p))
        for relative in dirs:
            directory=path/relative
            if not directory.resolve().is_relative_to(path.resolve()):continue
            for suffix in ('.svg','.png','.svgz','.xpm'):
                file=directory/(name+suffix)
                if file.is_file():return QIcon(str(file))
        for inherit in inventory[theme]['inherits']:
            icon=theme_icon(inherit,name,inventory,seen)
            if not icon.isNull():return icon
    except (OSError,configparser.Error,UnicodeError):pass
    return QIcon()


def import_font(source,data_root=None):
    source=Path(source)
    if source.suffix.lower() not in ('.ttf','.otf','.ttc') or not source.is_file() or source.stat().st_size>80_000_000:
        raise ValueError('Вибери файл TTF, OTF або TTC розміром до 80 МБ.')
    font=QRawFont(str(source),14)
    if not font.isValid():raise ValueError('Не вдалося прочитати цей шрифт.')
    root=Path(data_root) if data_root else Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))
    digest=hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    target=root/'fonts/seasonal-studio'/digest/source.name
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():shutil.copy2(source,target)
    return target


def import_icons(source,data_root=None):
    source=Path(source).resolve()
    if not source.is_dir() or not (source/'index.theme').is_file():
        raise ValueError('Обери папку набору іконок із файлом index.theme.')
    cfg=read_index(source/'index.theme')
    if not cfg.has_section('Icon Theme'):raise ValueError('Це не набір іконок.')
    root=Path(data_root) if data_root else Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))
    target=root/'icons'/source.name
    if target.resolve()==source:return target
    if target.resolve().is_relative_to(source) or source.is_relative_to(target.resolve()):
        raise ValueError('Папка джерела та встановлення не мають містити одна одну.')
    target.parent.mkdir(parents=True,exist_ok=True)
    staging=target.parent/('.import-'+uuid.uuid4().hex)
    backup=None
    try:
        shutil.copytree(source,staging,symlinks=True)
        if target.exists() or target.is_symlink():
            backup=root/'seasonal-overlay/icon-import-backups'/uuid.uuid4().hex/source.name
            backup.parent.mkdir(parents=True,exist_ok=True)
            target.rename(backup)
        staging.rename(target)
    except OSError:
        if staging.exists():shutil.rmtree(staging)
        if backup is not None and not target.exists():backup.rename(target)
        raise
    return target


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--import-icons')
    args=parser.parse_args()
    try:
        print(json.dumps({'path':str(import_icons(args.import_icons))},ensure_ascii=False))
    except (OSError,ValueError,configparser.Error) as exc:
        print(str(exc))
        raise SystemExit(1)
