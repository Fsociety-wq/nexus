"""Produce native-vector scene contact sheet and a real 3840x2160 example frame."""
import os,sys,time
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QImage,QPainter,QColor,QFont,QLinearGradient
from holiday_catalog import SCENES,PACKS
from holiday_renderer import HolidayRenderer

app=QApplication([])
root=Path(__file__).resolve().parent.parent/'assets/previews';root.mkdir(parents=True,exist_ok=True)
sheet=QImage(1280,1296,QImage.Format.Format_RGB32);sheet.fill(QColor('#121822'));out=QPainter(sheet)
bench=[]
for index,(key,scene) in enumerate(SCENES.items()):
 image=QImage(640,360,QImage.Format.Format_RGB32);p=QPainter(image)
 bg=QLinearGradient(0,0,640,360);bg.setColorAt(0,QColor('#102235'));bg.setColorAt(1,QColor('#312b40'));p.fillRect(image.rect(),bg)
 engine=HolidayRenderer(key,'maximum',1);engine.reset(1920,1080)
 for _ in range(16):engine.tick(.2)
 if 'fireworks' in scene.extras:engine.time=1.6
 engine.draw(p,640,360);p.end()
 x=index%4*320;y=index//4*216
 out.drawImage(QRectF(x,y,320,180),image)
 out.setPen(QColor('#e5e8f0'));out.setFont(QFont('Sans Serif',9));out.drawText(QRectF(x+6,y+181,308,32),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,scene.name)
 if key in ('holiday_fireworks','holiday_bats','holiday_pysanky'):
  frame=QImage(3840,2160,QImage.Format.Format_ARGB32_Premultiplied);frame.fill(0);p=QPainter(frame)
  engine.reset(3840,2160)
  engine.draw(p,3840,2160);p.end();frame.fill(0);p=QPainter(frame)
  start=time.perf_counter();engine.draw(p,3840,2160);bench.append((key,round((time.perf_counter()-start)*1000,1),len(engine.particles)))
  p.end()
  if key=='holiday_fireworks':frame.save(str(root/'holiday-4k.png'))
out.end();sheet.save(str(root/'holidays.png'))
print('4K example draw times (ms, particles):',bench)
