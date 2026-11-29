"""Portable wallpaper queues and bounded color extraction."""
import json
from collections import defaultdict
from pathlib import Path
from PySide6.QtCore import Qt,QUrl
from PySide6.QtGui import QColor,QImageReader
from wallpaper_files import wallpaper_kind


def build_playlist(paths,minutes=10):
    if not 1<=len(paths)<=20:raise ValueError('Обери від 1 до 20 файлів.')
    if isinstance(minutes,bool) or not isinstance(minutes,int) or not 1<=minutes<=1440:
        raise ValueError('Інтервал має бути від 1 до 1440 хвилин.')
    items=[]
    for path in dict.fromkeys(str(Path(p).absolute()) for p in paths):
        items.append({'source':QUrl.fromLocalFile(path).toString(),'kind':wallpaper_kind(path)})
    source=json.dumps({'items':items,'minutes':minutes},ensure_ascii=False)
    if len(source)>65536:raise ValueError('Шляхи в черзі завеликі. Обери менше файлів.')
    return source


def parse_playlist(source,check_files=False):
    try:data=json.loads(source)
    except (ValueError,TypeError):raise ValueError('Не вдалося прочитати чергу шпалер.')
    if not isinstance(data,dict) or not isinstance(data.get('items'),list) or not 1<=len(data['items'])<=20:
        raise ValueError('Черга має містити від 1 до 20 файлів.')
    minutes=data.get('minutes')
    if isinstance(minutes,bool) or not isinstance(minutes,int) or not 1<=minutes<=1440:
        raise ValueError('Некоректний інтервал черги.')
    for item in data['items']:
        if not isinstance(item,dict) or item.get('kind') not in {'image','gif','video'} or not isinstance(item.get('source'),str):
            raise ValueError('Некоректний елемент черги.')
        url=QUrl(item['source'])
        if len(item['source'])>4096 or not url.isLocalFile() or url.host() or not Path(url.toLocalFile()).is_absolute():
            raise ValueError('Черга підтримує лише локальні файли.')
        if check_files and wallpaper_kind(url.toLocalFile())!=item['kind']:
            raise ValueError('Тип файлу в черзі змінився. Збери чергу знову.')
    return data


def day_scene(hour):
    return 'ocean' if 6<=hour<18 else 'sunset' if 18<=hour<22 else 'stars'


def accent_from_image(filename):
    if wallpaper_kind(filename) not in ('image','gif'):raise ValueError('Для підбору кольору вибери фотографію або GIF.')
    reader=QImageReader(str(filename));size=reader.size()
    reader.setScaledSize(size.scaled(96,96,Qt.AspectRatioMode.KeepAspectRatio))
    image=reader.read()
    if image.isNull():raise ValueError('Не вдалося прочитати зображення.')
    bins=defaultdict(lambda:[0,0,0,0])
    for y in range(image.height()):
        for x in range(image.width()):
            color=image.pixelColor(x,y)
            if color.alpha()<128:continue
            rgb=(color.red(),color.green(),color.blue())
            bucket=bins[tuple(c//32 for c in rgb)]
            bucket[0]+=1
            for i in range(3):bucket[i+1]+=rgb[i]
    if not bins:raise ValueError('На зображенні немає непрозорих кольорів.')
    def score(bucket):
        n,r,g,b=bucket;color=QColor(round(r/n),round(g/n),round(b/n))
        return n*(.2+.8*color.hsvSaturationF())*(.2+.8*color.valueF())
    n,r,g,b=max(bins.values(),key=score)
    color=QColor(round(r/n),round(g/n),round(b/n))
    hue,saturation,value,_=color.getHsvF()
    return QColor.fromHsvF(max(0,hue),saturation,max(.5,min(.9,value))).name()
