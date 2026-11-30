"""Bounded user recipes, separate from settings; names are data, never paths."""
import json,unicodedata,uuid
from . import config
from .presets import STYLE_KEYS

LIMIT=32

def read(path):
    library=path.parent/'style-library.json'
    if not library.exists():return []
    if library.stat().st_size>65536:raise ValueError('Style library is too large; the original file has been preserved.')
    data=json.loads(library.read_text())
    if not isinstance(data,dict) or set(data)!={'version','styles'} or type(data['version']) is not int or data['version']!=1 or not isinstance(data['styles'],list) or len(data['styles'])>LIMIT:
        raise ValueError('Invalid style library; the original file has been preserved.')
    seen=set();names=set()
    for entry in data['styles']:
        if not isinstance(entry,dict) or set(entry)!={'id','name','settings'}:raise ValueError('Invalid saved style.')
        key=entry['id']
        if not isinstance(key,str) or not key.startswith('local-') or len(key)!=38:
            raise ValueError('Invalid saved style ID.')
        try:uuid.UUID(hex=key[6:])
        except ValueError as exc:raise ValueError('Invalid saved style ID.') from exc
        label=name(entry['name'])
        if key in seen or label.casefold() in names:raise ValueError('Duplicate saved style.')
        seen.add(key);names.add(label.casefold())
        if not isinstance(entry['settings'],dict) or set(entry['settings'])!=set(STYLE_KEYS):raise ValueError('Saved styles contain appearance settings only.')
        config.validate({**config.DEFAULTS,**entry['settings']})
    return data['styles']


def name(value):
    if not isinstance(value,str):raise ValueError('Назва стилю має бути текстом.')
    value=unicodedata.normalize('NFC',value.strip())
    if not 1<=len(value)<=48 or not value.isprintable():raise ValueError('Назва: від 1 до 48 видимих символів.')
    return value


def catalog(path):
    return [{'id':item['id'],'name':item['name'],'description':'Мій збережений стиль','aliases':[],
             'personal':True,'settings':dict(item['settings'])} for item in read(path)]


def save(label,proposal=None,path=None):
    from .design import signature,checked
    path=path or config.config_path();label=name(label)
    with config.locked(path):
        entries=read(path)
        if len(entries)>=LIMIT:raise ValueError('Збережено 32 стилі. Видали зайвий стиль перед додаванням нового.')
        if any(entry['name'].casefold()==label.casefold() for entry in entries):raise ValueError('Стиль із такою назвою вже є. Обери іншу назву.')
        settings=config.read(path)
        if proposal is not None:
            if not isinstance(proposal,dict) or set(proposal)-{'base','changes','diff','notes'}:raise ValueError('Invalid style proposal.')
            if proposal.get('base')!=signature(settings):raise ValueError('Оформлення змінилося. Онови перегляд перед збереженням.')
            settings=config.validate({**settings,**checked(proposal.get('changes'))})
        entry={'id':'local-'+uuid.uuid4().hex,'name':label,'settings':{key:settings[key] for key in STYLE_KEYS}}
        config.atomic_write(path.parent/'style-library.json',{'version':1,'styles':entries+[entry]})
    return entry['id']


def remove(key,path=None):
    path=path or config.config_path()
    with config.locked(path):
        entries=read(path)
        kept=[entry for entry in entries if entry['id']!=key]
        if len(kept)==len(entries):raise ValueError('Збережений стиль не знайдено. Вбудовані стилі не видаляються.')
        config.atomic_write(path.parent/'style-library-before-delete.json',{'version':1,'styles':entries})
        config.atomic_write(path.parent/'style-library.json',{'version':1,'styles':kept})
