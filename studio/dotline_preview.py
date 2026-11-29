"""Small local preview of Dotline motion, without changing KDE."""
import math
from PySide6.QtCore import Qt,QTimer,QElapsedTimer,QRectF
from PySide6.QtGui import QPainter,QColor,QPen
from PySide6.QtWidgets import QWidget
from dotline_motion import MOTION_PRESETS

class MotionPreview(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);self.preset='soft';self.setMinimumHeight(110)
        self.clock=QElapsedTimer();self.clock.start()
        self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self.update)
    def showEvent(self,event):
        super().showEvent(event);self.clock.restart();self.timer.start()
    def hideEvent(self,event):
        self.timer.stop();super().hideEvent(event)
    def choose(self,key):
        if key in MOTION_PRESETS:self.preset=key;self.clock.restart();self.update()
    def paintEvent(self,event):
        _,duration,distance,scale=MOTION_PRESETS[self.preset]
        elapsed=self.clock.elapsed()%2200
        closing=elapsed>=1400
        t=min(1,max(0,(elapsed-1400 if closing else elapsed)/(duration*(.75 if closing else 1))))
        eased=t*t*t if closing else 1-(1-t)**3
        progress=1-eased if closing else eased
        factor=scale+(1-scale)*progress
        dy=-distance*.5*eased if closing else distance*(1-eased)
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#101010'));p.drawRoundedRect(self.rect(),14,14)
        p.setOpacity(progress);p.translate(self.width()/2,self.height()/2+dy);p.scale(factor,factor)
        p.setBrush(QColor('#242424'));p.setPen(QPen(QColor('#686868'),1))
        p.drawRoundedRect(QRectF(-105,-36,210,72),10,10)
        p.setPen(QColor('#fafafa'));p.drawText(QRectF(-90,-30,170,25),Qt.AlignmentFlag.AlignVCenter,'Dotline Motion')
        p.setPen(QPen(QColor('#777777'),2));p.drawLine(-88,8,65,8);p.drawLine(-88,20,18,20)
        p.setBrush(QColor('#e64439'));p.setPen(Qt.PenStyle.NoPen);p.drawEllipse(QRectF(84,-22,5,5));p.end()
