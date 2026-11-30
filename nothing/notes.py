"""Small local plain-text notes with revision checks and one previous version."""
import hashlib,json,re
from . import config

LIMIT=8192

def _read(file,missing=False):
    if file.is_symlink():raise ValueError('Нотатки не читаються через символічне посилання.')
    if not file.exists():
        if missing:return {'text':'','revision':'missing'}
        raise ValueError('Попередньої версії нотатки немає.')
    if not file.is_file() or file.stat().st_size>65536:raise ValueError('Некоректний файл нотаток; оригінал збережено.')
    with file.open('rb') as stream:raw=stream.read(65537)
    if len(raw)>65536:raise ValueError('Файл нотаток завеликий; оригінал збережено.')
    try:
        data=json.loads(raw)
        if not isinstance(data,dict) or set(data)!={'version','text'} or type(data['version']) is not int or data['version']!=1:
            raise ValueError('schema')
        _text(data['text'])
    except (ValueError,UnicodeError) as exc:raise ValueError('Нотатки пошкоджені або мають невідомий формат. Файл збережено без змін.') from exc
    return {'text':data['text'],'revision':hashlib.sha256(raw).hexdigest()}


def _text(value):
    if not isinstance(value,str) or len(value)>LIMIT:raise ValueError('Нотатка має містити не більше 8192 символів.')
    try:units=len(value.encode('utf-16-le'))//2
    except UnicodeEncodeError as exc:raise ValueError('Нотатка містить некоректний Unicode.') from exc
    if units>LIMIT:raise ValueError('Нотатка має містити не більше 8192 символів редактора.')


def read(path=None):
    path=path or config.config_path()
    value=_read(path.parent/'notes.json',missing=True)
    previous=path.parent/'notes.previous.json'
    value['hasPrevious']=previous.is_file() and not previous.is_symlink()
    return value


def _check_revision(expected,current):
    if not isinstance(expected,str) or expected!='missing' and not re.fullmatch('[a-f0-9]{64}',expected):raise ValueError('Некоректна версія нотатки.')
    if expected!=current['revision']:raise ValueError('Нотатку змінила інша програма. Чернетку не перезаписано; перечитай файл перед збереженням.')


def write(text,expected,path=None):
    _text(text);path=path or config.config_path()
    with config.locked(path):
        current=read(path);_check_revision(expected,current)
        if text!=current['text'] or current['revision']=='missing':
            config.atomic_write(path.parent/'notes.previous.json',{'version':1,'text':current['text']})
            config.atomic_write(path.parent/'notes.json',{'version':1,'text':text})
        return read(path)


def restore(expected,path=None):
    path=path or config.config_path()
    with config.locked(path):
        current=read(path);_check_revision(expected,current)
        previous=_read(path.parent/'notes.previous.json')
        # Preserve the version being replaced before committing the restored note.
        config.atomic_write(path.parent/'notes.before-restore.json',{'version':1,'text':current['text']})
        config.atomic_write(path.parent/'notes.json',{'version':1,'text':previous['text']})
        return read(path)
