"""Managed local installation. Refuses conflicts; uninstall preserves edited files."""
from __future__ import annotations
import hashlib,json,os,shutil,sys,tempfile,uuid
from pathlib import Path

PAYLOAD=('VERSION','packaging','shell.qml','shell','components','modules','services','config','themes','assets','hypr','session','scripts','nothing','README.md','LICENSE','docs')

def sha(path: Path) -> str:return hashlib.sha256(path.read_bytes()).hexdigest()

def safe_parent(path: Path,prefix: Path):
    if prefix!=path and prefix not in path.parents:raise ValueError('Path escapes local installation prefix.')
    for parent in (path,*path.parents):
        if parent.is_symlink():raise ValueError('Refusing symlink installation path: '+str(parent))
        if parent==prefix:break

def install(source: Path,prefix: Path) -> Path:
    prefix=prefix.absolute();base=prefix/'share/nothing-shell';manifest=base/'installation.json'
    if manifest.exists():raise ValueError('Nothing Shell is already installed here. Uninstall first; modified files will be preserved.')
    release=base/'app'
    targets={prefix/'bin/nothing-shell':'nested',prefix/'bin/nothing-session':'session'}
    desktop=prefix/'share/wayland-sessions/nothing-shell.desktop'
    for target in [manifest,release,desktop,*targets]:
        safe_parent(target,prefix)
        if target.exists():raise ValueError('Existing file will not be replaced: '+str(target))
    base.mkdir(parents=True,exist_ok=True)
    staging=base/('.stage-'+uuid.uuid4().hex);created=[]
    try:
        staging.mkdir()
        for item in PAYLOAD:
            origin=source/item;target=staging/item
            if origin.is_dir():shutil.copytree(origin,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            else:shutil.copy2(origin,target)
        staging.rename(release);created.append(release)
        for path,mode in targets.items():
            path.parent.mkdir(parents=True,exist_ok=True)
            # A Python wrapper avoids shell quoting of paths with spaces or metacharacters.
            path.write_text('#!'+sys.executable+'\nimport os,sys\nos.execv('+repr(sys.executable)+', ['+repr(sys.executable)+','+repr(str(release/'scripts/nothing-start'))+','+repr('--'+mode)+']+sys.argv[1:])\n')
            path.chmod(0o755);created.append(path)
        desktop.parent.mkdir(parents=True,exist_ok=True)
        # Desktop Exec quoting follows desktop-entry syntax, not shell syntax.
        command=str(prefix/'bin/nothing-session').replace('\\','\\\\').replace('"','\\"').replace('`','\\`').replace('$','\\$').replace('%','%%')
        desktop.write_text((source/'session/nothing-shell.desktop.in').read_text().replace('@SESSION_EXEC@','"'+command+'"'))
        created.append(desktop)
        files={str(path.relative_to(prefix)):sha(path) for path in [*release.rglob('*'),*targets,desktop] if path.is_file()}
        created.append(manifest);manifest.write_text(json.dumps({'version':1,'appVersion':(source/'VERSION').read_text().strip(),'files':files},indent=2))
    except Exception:
        for path in reversed(created):
            if path.is_dir():shutil.rmtree(path)
            elif path.exists():path.unlink()
        raise
    finally:
        if staging.exists():shutil.rmtree(staging)
    return desktop

def uninstall(prefix: Path) -> list[str]:
    prefix=prefix.absolute();base=prefix/'share/nothing-shell';manifest=base/'installation.json'
    safe_parent(manifest,prefix)
    data=json.loads(manifest.read_text())
    if data.get('version')!=1 or not isinstance(data.get('files'),dict):raise ValueError('Invalid install manifest.')
    candidates=[]
    for relative,digest in data['files'].items():
        path=prefix/relative;safe_parent(path,prefix)
        if (path not in [prefix/'bin/nothing-shell',prefix/'bin/nothing-session',prefix/'share/wayland-sessions/nothing-shell.desktop'] and base/'app' not in path.parents) or '..' in Path(relative).parts:
            raise ValueError('Unexpected path in installation manifest.')
        candidates.append((path,digest))
    preserved=[]
    for path,digest in candidates:
        if path.exists():
            if path.is_file() and sha(path)==digest:path.unlink()
            else:preserved.append(str(path))
    manifest.unlink()
    if base.exists():
        for directory in sorted((p for p in base.rglob('*') if p.is_dir()),key=lambda p:len(p.parts),reverse=True):
            try:directory.rmdir()
            except OSError:pass
        try:base.rmdir()
        except OSError:pass
    return preserved
