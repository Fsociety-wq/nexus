"""Bounded local raster imports. No downloads, image rewriting or desktop commands."""
import hashlib,os,re,struct,tempfile,zlib
from pathlib import Path
from urllib.parse import unquote,urlsplit
from . import config

MAX_BYTES=25*1024*1024
MAX_PIXELS=36_000_000
CACHE_LIMIT=12
ID=re.compile(r'[a-f0-9]{64}\.(?:png|jpg)\Z')


def dimensions(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        offset=8;size=None;image=False
        for _ in range(10000):
            if offset+12>len(data):break
            length=struct.unpack_from('>I',data,offset)[0];kind=data[offset+4:offset+8]
            end=offset+12+length
            if end>len(data):raise ValueError('PNG обірваний.')
            if zlib.crc32(data[offset+4:end-4]) & 0xffffffff != struct.unpack_from('>I',data,end-4)[0]:raise ValueError('PNG має пошкоджену контрольну суму.')
            if size is None:
                if kind!=b'IHDR' or length!=13:raise ValueError('Некоректний заголовок PNG.')
                width,height,depth,colour,compression,filtering,interlace=struct.unpack_from('>IIBBBBB',data,offset+8)
                allowed={0:(1,2,4,8,16),2:(8,16),3:(1,2,4,8),4:(8,16),6:(8,16)}
                if depth not in allowed.get(colour,()) or compression or filtering or interlace not in (0,1):raise ValueError('Непідтримуваний PNG.')
                size=(width,height)
            elif kind==b'IHDR':raise ValueError('PNG містить повторний заголовок.')
            if kind==b'acTL':raise ValueError('Вибери статичний PNG або JPG; анімовані шпалери тут не підтримуються.')
            if kind==b'IDAT':image=True
            if kind==b'IEND':
                if length or not image or end!=len(data):raise ValueError('Некоректний кінець PNG.')
                return _bounded(size,'png')
            offset=end
        raise ValueError('PNG неповний або містить забагато блоків.')
    if data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'):
        offset=2
        for _ in range(4096):
            if offset+4>len(data) or offset>1024*1024:break
            if data[offset]!=255:break
            while offset<min(len(data),1024*1024) and data[offset]==255:offset+=1
            if offset>=len(data) or offset>=1024*1024:break
            marker=data[offset];offset+=1
            if marker in (0xda,0xd9):break
            if marker==0x01 or 0xd0<=marker<=0xd7:continue
            if offset+2>len(data):break
            length=int.from_bytes(data[offset:offset+2],'big')
            if length<2 or offset+length>len(data):break
            if marker in (0xc0,0xc2):
                if length<8:break
                depth=data[offset+2];height=int.from_bytes(data[offset+3:offset+5],'big');width=int.from_bytes(data[offset+5:offset+7],'big');components=data[offset+7]
                if depth!=8 or components not in (1,3,4) or length!=8+components*3:break
                return _bounded((width,height),'jpg')
            offset+=length
        raise ValueError('Некоректний JPG або непідтримуваний заголовок. Вибери звичайний PNG/JPG.')
    raise ValueError('Підтримуються лише локальні статичні PNG та JPG.')


def _bounded(size,extension):
    width,height=size
    if not 0<width<=16384 or not 0<height<=16384 or width*height>MAX_PIXELS:
        raise ValueError('Зображення завелике: максимум 36 мегапікселів і 16384 пікселі на сторону.')
    return width,height,extension


def source_path(value):
    if not isinstance(value,str) or len(value)>8192:raise ValueError('Вибери локальний файл зображення.')
    if value.lower().startswith('file:'):
        url=urlsplit(value)
        if url.netloc.lower() not in ('','localhost') or url.query or url.fragment:raise ValueError('Мережеві файли й URL не підтримуються.')
        value=unquote(url.path)
    path=Path(value)
    if not path.is_absolute() or not path.is_file():raise ValueError('Вибери наявний локальний PNG або JPG.')
    return path


def folder(path):
    directory=path.parent/'wallpapers'
    if directory.is_symlink():raise ValueError('Кеш шпалер не може бути посиланням.')
    return directory


def url(data,path=None):
    path=path or config.config_path();key=data.get('wallpaper','')
    if not key or not isinstance(key,str) or not ID.fullmatch(key):return ''
    try:
        file=folder(path)/key
        return file.absolute().as_uri() if file.is_file() and not file.is_symlink() else ''
    except (ValueError,OSError):return ''


def import_image(value,path=None):
    path=path or config.config_path();source=source_path(value)
    if source.stat().st_size>MAX_BYTES:raise ValueError('Файл завеликий: максимум 25 МіБ.')
    with source.open('rb') as stream:data=stream.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError('Файл завеликий: максимум 25 МіБ.')
    width,height,extension=dimensions(data);key=hashlib.sha256(data).hexdigest()+'.'+extension
    with config.locked(path):
        current=config.read(path);directory=folder(path);directory.mkdir(mode=0o700,exist_ok=True)
        existing=[file for file in directory.iterdir() if ID.fullmatch(file.name) and file.is_file() and not file.is_symlink()]
        target=directory/key
        if target.is_symlink():raise ValueError('Посилання замість копії шпалер не підтримується.')
        if not target.exists() and len(existing)>=CACHE_LIMIT:raise ValueError('У кеші 12 зображень. Очисти невикористані копії кнопкою нижче.')
        if not target.exists() or target.stat().st_size!=len(data) or hashlib.sha256(target.read_bytes()).hexdigest()!=key.split('.')[0]:
            fd,temporary=tempfile.mkstemp(dir=directory,prefix='.wallpaper-')
            try:
                with os.fdopen(fd,'wb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
                os.replace(temporary,target)
            finally:Path(temporary).unlink(missing_ok=True)
        current['wallpaper']=key;current=config.validate(current);config.atomic_write(path,current)
    return current,{'width':width,'height':height}


def cleanup(path=None):
    path=path or config.config_path();removed=0
    with config.locked(path):
        current=config.read(path);directory=folder(path)
        if directory.exists():
            for file in directory.iterdir():
                if file.name!=current['wallpaper'] and ID.fullmatch(file.name) and file.is_file() and not file.is_symlink():file.unlink();removed+=1
    return removed,current
