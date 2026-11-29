"""Verify and unpack the bundled preview, without executing downloaded code or touching KDE."""
from __future__ import annotations
import hashlib,json,os,shutil,tarfile,tempfile
from pathlib import Path,PurePosixPath
ASSETS=Path(__file__).with_name('assets')/'nothing-shell'

def release_info(assets=ASSETS):
    data=json.loads((assets/'release.json').read_text())
    name=data.get('archive','')
    if Path(name).name!=name or not name.endswith('.tar.gz'):raise ValueError('Некоректна назва пакета Nothing Shell.')
    if not isinstance(data.get('sha256'),str) or len(data['sha256'])!=64:raise ValueError('Некоректна контрольна сума пакета.')
    return data

def verify_cached(root,files):
    for relative,digest in files.items():
        path=root/relative
        if '..' in Path(relative).parts or Path(relative).is_absolute():raise ValueError('Некоректний шлях у кеші.')
        if path.is_symlink() or any(p.is_symlink() for p in path.parents if p!=root.parent and root in p.parents):raise ValueError('Посилання у файлах Nothing Shell не дозволені.')
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Файли Nothing Shell змінено. Збережи власні правки й видали цей кеш перед повторним установленням: '+str(root))

def unpack(state_root:Path,assets=ASSETS):
    data=release_info(assets);archive=assets/data['archive']
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=data['sha256']:raise ValueError('Контрольна сума Nothing Shell не збігається. Пакет не запущено.')
    files={};contents={};modes={};total=0;prefixes=set()
    with tarfile.open(archive,'r:gz') as tar:
        members=tar.getmembers()
        if len(members)>2000:raise ValueError('Забагато файлів у пакеті.')
        for member in members:
            parts=PurePosixPath(member.name).parts
            if not parts or member.name.startswith('/') or '..' in parts or not (member.isfile() or member.isdir()):raise ValueError('Небезпечний шлях або тип файла в пакеті.')
            prefixes.add(parts[0]);total+=member.size
            if member.size<0 or total>32*1024*1024:raise ValueError('Пакет перевищує ліміт розпакування.')
            if member.isdir():continue
            relative=PurePosixPath(*parts[1:]).as_posix()
            if len(parts)<2 or relative in files:raise ValueError('Некоректний або повторений файл пакета.')
            content=tar.extractfile(member).read();contents[relative]=content;modes[relative]=member.mode
            files[relative]=hashlib.sha256(content).hexdigest()
        if len(prefixes)!=1 or 'scripts/nothing-start' not in files or 'VERSION' not in files:raise ValueError('Пакет Nothing Shell неповний.')
    parent=state_root/'nothing-shell/releases'
    for path in (state_root/'nothing-shell',parent):
        if path.is_symlink():raise ValueError('Каталог Nothing Shell не може бути посиланням.')
    parent.mkdir(parents=True,exist_ok=True)
    target=parent/data['sha256'][:20]
    if target.is_symlink():raise ValueError('Кеш Nothing Shell не може бути посиланням.')
    if target.exists():verify_cached(target,files);return target,data
    stage=Path(tempfile.mkdtemp(prefix='.unpack-',dir=parent))
    try:
        for relative,content in contents.items():
            destination=stage/relative;destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_bytes(content);destination.chmod(0o755 if modes[relative] & 0o111 else 0o644)
        (stage/'complete.json').write_text(json.dumps({'sha256':data['sha256'],'files':files}))
        stage.rename(target)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return target,data
