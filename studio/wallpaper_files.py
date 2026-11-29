"""Validate local wallpaper choices without decoding video into memory."""
from pathlib import Path
from PySide6.QtGui import QImageReader

IMAGES={'.jpg','.jpeg','.png','.webp','.bmp'}
VIDEOS={'.mp4','.webm','.mkv','.mov'}


def wallpaper_kind(filename):
    path=Path(filename)
    try:exists=path.is_file()
    except OSError:exists=False
    if not exists:raise ValueError('Файл шпалер не знайдено.')
    suffix=path.suffix.lower()
    if suffix in IMAGES or suffix=='.gif':
        reader=QImageReader(str(path))
        size=reader.size()
        if not reader.canRead() or size.width()<=0 or size.height()<=0 or size.width()*size.height()>24_000_000:
            raise ValueError('Зображення пошкоджене або перевищує 24 мегапікселі.')
        return 'gif' if suffix=='.gif' else 'image'
    if suffix in VIDEOS:
        if path.stat().st_size==0:raise ValueError('Відеофайл порожній.')
        return 'video'
    raise ValueError('Вибери JPG, PNG, WebP, GIF або відео MP4 / WebM / MKV / MOV.')
