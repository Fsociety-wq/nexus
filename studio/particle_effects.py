"""Additional lightweight, code-drawn particle styles."""
import math
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPen, QFont, QPainterPath, QRadialGradient

EXTRA_LABELS = {'rain': '🌧 Неоновий дощ', 'stars': '✦ Мерехтливі зорі',
    'meteors': '☄ Зорепад', 'bubbles': '◌ Мильні бульбашки',
    'embers': '🔥 Іскри вогнища', 'confetti': '🎊 Конфеті', 'matrix': '⌨ Цифровий дощ', 'butterflies':'🦋 Метелики',
    'lanterns':'🏮 Ліхтарики', 'diamonds':'◇ Кристали', 'bokeh':'◉ М’яке світло'}


def advance(p, mode, dt, width, height):
    if mode not in EXTRA_LABELS:
        return False
    p['phase'] += dt
    p['angle'] += p['spin']*dt
    if mode in ('bubbles', 'embers', 'lanterns', 'bokeh'):
        p['x'] += math.sin(p['phase'])*18*dt
        p['y'] -= p['speed']*dt*(.35 if mode in ('lanterns','bokeh') else .7 if mode=='bubbles' else 1.4)
        if p['y'] < -35:
            p['y'] = height+30
    elif mode=='butterflies':
        p['x']+=math.sin(p['phase']*2.1)*26*dt
        p['y']+=p['speed']*.35*dt
    elif mode=='diamonds':
        p['x']+=math.cos(p['phase']*.4)*6*dt
        p['y']+=p['speed']*.25*dt
    elif mode == 'rain':
        p['x'] -= 24*dt
        p['y'] += p['speed']*6*dt
    elif mode == 'meteors':
        p['x'] += p['speed']*3*dt
        p['y'] += p['speed']*1.6*dt
    elif mode == 'stars':
        p['y'] += 1.5*dt
    elif mode == 'matrix':
        p['y'] += p['speed']*2*dt
    else:
        p['x'] += math.sin(p['phase'])*18*dt
        p['y'] += p['speed']*dt
    if p['y'] > height+80:
        p['y'] = -80
    p['x'] = (p['x']+80) % (width+160)-80
    return True


def paint(painter, p, mode, color):
    if mode not in EXTRA_LABELS:
        return False
    s, phase, tint = p['size'], p['phase'], p['tint']
    if mode=='butterflies':
        wing=.35+.65*abs(math.sin(phase*5))
        c=color('#d8afff' if tint<.5 else '#ffc8dd');c.setAlpha(180)
        painter.setBrush(c)
        painter.drawEllipse(QRectF(-s*1.3*wing,-s*.9,s*1.3*wing,s*1.4))
        painter.drawEllipse(QRectF(0,-s*.9,s*1.3*wing,s*1.4))
        painter.drawEllipse(QRectF(-s*.85*wing,s*.2,s*.85*wing,s*.9))
        painter.drawEllipse(QRectF(0,s*.2,s*.85*wing,s*.9))
        painter.setPen(QPen(color('#efe7ff'),1));painter.drawLine(0,-int(s*.6),0,int(s*.9))
    elif mode=='lanterns':
        glow=QRadialGradient(0,0,s*2.5)
        glow.setColorAt(0,QColor(255,164,74,55));glow.setColorAt(1,QColor(255,164,74,0))
        painter.setBrush(glow);painter.drawEllipse(QRectF(-s*2.5,-s*2.5,s*5,s*5))
        c=color('#ffcd8c');c.setAlpha(165);painter.setBrush(c)
        painter.setPen(QPen(color('#ffddac'),.8));painter.drawRoundedRect(QRectF(-s*.65,-s,s*1.3,s*1.8),s*.3,s*.3)
        painter.drawLine(-int(s*.5),int(s),int(s*.5),int(s))
        painter.drawLine(0,int(s),0,int(s*1.5))
    elif mode=='diamonds':
        c=color('#b8eaff');c.setAlpha(90+int(60*(math.sin(phase)+1)/2))
        painter.setPen(QPen(c,1));painter.setBrush(QColor(c.red(),c.green(),c.blue(),24))
        path=QPainterPath();path.moveTo(0,-s*1.5);path.lineTo(s*.8,0);path.lineTo(0,s*1.5);path.lineTo(-s*.8,0);path.closeSubpath()
        painter.drawPath(path);painter.drawLine(0,-int(s*1.5),0,int(s*1.5));painter.drawLine(-int(s*.8),0,int(s*.8),0)
    elif mode=='bokeh':
        radius=s*3.2
        c=color(['#e2bbff','#a7dfff','#ffc7b2'][int(tint*3)%3])
        c.setAlpha(65+int(25*math.sin(phase)))
        gradient=QRadialGradient(0,0,radius);gradient.setColorAt(0,c)
        edge=QColor(c);edge.setAlpha(0);gradient.setColorAt(1,edge)
        painter.setBrush(gradient);painter.drawEllipse(QRectF(-radius,-radius,radius*2,radius*2))
    elif mode == 'rain':
        c = color('#a7baff' if tint < .6 else '#e8abff')
        c.setAlpha(80+int(tint*120))
        painter.setPen(QPen(c, 1.2))
        painter.drawLine(0, 0, -3, int(s*4))
    elif mode == 'stars':
        c = color('#d3eaff')
        c.setAlphaF(.2+.7*(math.sin(phase*1.3)+1)/2)
        painter.setBrush(c)
        painter.drawEllipse(QRectF(-1.5, -1.5, 3, 3))
        if s > 6:
            painter.setPen(QPen(c, .8))
            painter.drawLine(-int(s*.7), 0, int(s*.7), 0)
            painter.drawLine(0, -int(s*.7), 0, int(s*.7))
    elif mode == 'meteors':
        c = color('#a8dfff')
        for i in range(12):
            c.setAlpha(int(200*(1-i/12)))
            painter.setPen(QPen(c, max(.5, 2-i*.12)))
            painter.drawLine(-i*4, -i*2, -i*4-4, -i*2-2)
        painter.setBrush(color('#ffffff'))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QRectF(-1.5, -1.5, 3, 3))
    elif mode == 'bubbles':
        c = color('#a7eaff')
        c.setAlpha(130)
        radius = s*2.3
        painter.setBrush(QColor(130, 220, 255, 12))
        painter.setPen(QPen(c, 1))
        painter.drawEllipse(QRectF(-radius, -radius, radius*2, radius*2))
        painter.setPen(QPen(QColor(255, 255, 255, 180), 1.5))
        painter.drawArc(QRectF(-radius*.75, -radius*.75, radius*1.5, radius*1.5), 45*16, 60*16)
    elif mode == 'embers':
        c = color('#ffb45f' if tint < .7 else '#ffe8a3')
        c.setAlphaF(.25+.6*(math.sin(phase)+1)/2)
        painter.setBrush(c)
        painter.drawEllipse(QRectF(-s*.2, -s*.45, s*.4, s*.9))
    elif mode == 'confetti':
        palette = ['#ffa1c9', '#a6e3ff', '#ffdf8d', '#b4f5b2', '#c4abff']
        painter.setBrush(color(palette[int(tint*5)%5]))
        painter.drawRoundedRect(QRectF(-s*.3, -s*.65, s*.6, s*1.3), 1, 1)
    elif mode == 'matrix':
        font = QFont('Monospace', 10)
        font.setStyleHint(QFont.StyleHint.TypeWriter)
        painter.setFont(font)
        for i in range(6):
            c = color('#b9ffd5' if i == 0 else '#55e79c')
            c.setAlpha(190-i*28)
            painter.setPen(c)
            value = '1' if (int(phase*3)+i+int(tint*10))%3 else '0'
            painter.drawText(0, -i*15, value)
    return True
