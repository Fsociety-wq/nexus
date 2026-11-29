"""Small original generative wallpapers; high resolution only on explicit save."""
import hashlib,json,random
from PySide6.QtCore import Qt,QRectF,QSaveFile,QIODevice
from PySide6.QtGui import QImage,QPainter,QColor,QLinearGradient,QPen

PALETTES={'Лаванда':['#201d36','#6f5a91','#d9a9c6'],
    'М’ята':['#102b30','#3d7d78','#c2e7cc'],
    'Захід сонця':['#242340','#a76178','#f3c69d'],
    'Dotline':['#111111','#e9e7e1','#e64439'],
    'Океан':['#0a203a','#246c91','#83d9d0']}
RESOLUTIONS=[(1920,1080),(2560,1440),(3840,2160)]


def validate(recipe):
    if not isinstance(recipe,dict) or recipe.get('pattern') not in ('gradient','dots','orbits'):raise ValueError('Невідомий візерунок.')
    colors=recipe.get('colors',[])
    if not isinstance(colors,list) or len(colors)!=3 or any(not isinstance(c,str) or not QColor(c).isValid() for c in colors):raise ValueError('Потрібні три коректні кольори.')
    seed=recipe.get('seed',0)
    if not isinstance(seed,int) or isinstance(seed,bool) or not 0<=seed<=9999:raise ValueError('Некоректний варіант.')
    return {'pattern':recipe['pattern'],'colors':[QColor(c).name() for c in colors],'seed':seed}


def render(recipe,width=640,height=360):
    recipe=validate(recipe)
    if (width,height) not in RESOLUTIONS and (width,height)!=(640,360):raise ValueError('Непідтримуваний розмір.')
    image=QImage(width,height,QImage.Format.Format_RGB32)
    p=QPainter(image);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.scale(width/960,height/540)
    colors=[QColor(c) for c in recipe['colors']];rng=random.Random(recipe['seed'])
    gradient=QLinearGradient(0,0,960,540)
    for stop,c in zip([0,.55,1],colors):gradient.setColorAt(stop,c)
    if recipe['pattern']=='gradient':
        p.fillRect(QRectF(0,0,960,540),gradient)
        p.setPen(Qt.PenStyle.NoPen)
        for _ in range(4):
            c=QColor(colors[rng.randrange(3)]);c.setAlpha(28);p.setBrush(c)
            p.drawEllipse(QRectF(rng.randint(-300,700),rng.randint(-200,300),rng.randint(350,900),rng.randint(350,700)))
    else:
        p.fillRect(QRectF(0,0,960,540),colors[0]);p.setPen(Qt.PenStyle.NoPen)
        if recipe['pattern']=='dots':
            for y in range(16,540,20):
                for x in range(16,960,20):
                    c=QColor(colors[1]);c.setAlpha(rng.randint(24,115));p.setBrush(c)
                    r=rng.choice([1.2,1.8,2.4]);p.drawEllipse(QRectF(x-r,y-r,r*2,r*2))
            p.setBrush(colors[2]);p.drawEllipse(QRectF(700,180,28,28))
        else:
            cx=rng.randint(470,750);cy=rng.randint(180,370)
            p.setBrush(Qt.BrushStyle.NoBrush)
            for index in range(7):
                c=QColor(colors[1]);c.setAlpha(max(25,190-index*24));p.setPen(QPen(c,2 if index%2 else 5))
                r=60+index*36;p.drawEllipse(QRectF(cx-r,cy-r,r*2,r*2))
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(colors[2]);p.drawEllipse(QRectF(cx+85,cy-80,32,32))
    p.end();return image


def key(recipe,size):return hashlib.sha256(json.dumps([validate(recipe),size,1],sort_keys=True).encode()).hexdigest()[:20]


def save(image,path):
    output=QSaveFile(str(path))
    if not output.open(QIODevice.OpenModeFlag.WriteOnly):raise OSError(output.errorString())
    if not image.save(output,'PNG'):
        output.cancelWriting();raise OSError('Не вдалося записати PNG.')
    if not output.commit():raise OSError(output.errorString())
