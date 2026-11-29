"""Original 5x7 digits drawn as dots; no proprietary font dependency."""
from PySide6.QtCore import QRectF,Qt
from PySide6.QtGui import QColor

DIGITS={
 '0':['01110','10001','10011','10101','11001','10001','01110'],
 '1':['00100','01100','00100','00100','00100','00100','01110'],
 '2':['01110','10001','00001','00010','00100','01000','11111'],
 '3':['11110','00001','00001','01110','00001','00001','11110'],
 '4':['00010','00110','01010','10010','11111','00010','00010'],
 '5':['11111','10000','10000','11110','00001','00001','11110'],
 '6':['01110','10000','10000','11110','10001','10001','01110'],
 '7':['11111','00001','00010','00100','01000','01000','01000'],
 '8':['01110','10001','10001','01110','10001','10001','01110'],
 '9':['01110','10001','10001','01111','00001','00001','01110'],
 ':':['0','0','1','0','1','0','0']}


def draw_time(painter,rect,text,color='#efeee9'):
    widths=[len(DIGITS[c][0]) for c in text if c in DIGITS]
    if len(widths)!=len(text):return
    columns=sum(widths)+max(0,len(text)-1)
    pitch=min(rect.width()/columns,rect.height()/7)
    x=rect.x()+(rect.width()-columns*pitch)/2
    y=rect.y()+(rect.height()-7*pitch)/2
    painter.save();painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(QColor(color))
    for char,width in zip(text,widths):
        for row,line in enumerate(DIGITS[char]):
            for col,value in enumerate(line):
                if value=='1':painter.drawEllipse(QRectF(x+col*pitch+.2*pitch,y+row*pitch+.2*pitch,.6*pitch,.6*pitch))
        x+=(width+1)*pitch
    painter.restore()
