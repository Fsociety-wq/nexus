"""Click-through desktop clock and a manually controlled focus timer."""
import math
import time
from datetime import datetime
from dot_matrix import draw_time
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPen

DAYS = ['Понеділок', 'Вівторок', 'Середа', 'Четвер', 'П’ятниця', 'Субота', 'Неділя']
MONTHS = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня',
          'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']


class FocusTimer:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.duration = 25*60
        self.remaining = self.duration
        self.deadline = None
        self.phase = 'focus'
        self.started = False

    def start(self, minutes=25, phase='focus'):
        self.duration = max(1, min(120, int(minutes)))*60
        self.remaining = self.duration
        self.deadline = self.clock()+self.remaining
        self.phase = phase
        self.started = True

    def toggle_pause(self):
        if not self.started or self.remaining <= 0:
            return
        if self.deadline is None:
            self.deadline = self.clock()+self.remaining
        else:
            self.remaining = max(0, self.deadline-self.clock())
            self.deadline = None

    def reset(self):
        self.deadline = None
        self.started = False
        self.remaining = self.duration

    def tick(self):
        if self.deadline is None:
            return False
        self.remaining = max(0, self.deadline-self.clock())
        if self.remaining == 0:
            self.deadline = None
            return True
        return False

    def label(self):
        seconds = math.ceil(self.remaining)
        return f'{seconds//60:02d}:{seconds%60:02d}'


class DesktopWidgets:
    def __init__(self, settings):
        self.settings = settings
        self.enabled = settings.value('widget_clock_enabled', False, type=bool)
        self.style = str(settings.value('widget_style', 'glass'))
        self.x = max(0, min(100, int(settings.value('widget_x', 3))))
        self.y = max(0, min(100, int(settings.value('widget_y', 10))))
        self.scale = max(.6, min(1.6, float(settings.value('widget_scale', 1.))))
        self.opacity = max(.2, min(1., float(settings.value('widget_opacity', .9))))
        self.seconds = settings.value('widget_seconds', False, type=bool)
        self.focus = FocusTimer()

    def configure(self, key, value):
        setattr(self, key, value)
        self.settings.setValue('widget_clock_enabled' if key == 'enabled' else 'widget_'+key, value)

    def draw(self, painter, width, height, now=None):
        focus = self.focus
        if not self.enabled and not focus.started:
            return
        now = now or datetime.now()
        scale = min(self.scale, width/340, height/250)
        w, h = 316*scale, (212 if self.enabled and focus.started else 144)*scale
        x, y = (width-w)*self.x/100, (height-h)*self.y/100
        p = painter
        p.save()
        p.translate(x, y)
        p.scale(scale, scale)
        p.setOpacity(self.opacity)
        h /= scale
        accent = '#ed655b' if self.style=='dotline' else '#9ae8ff' if self.style != 'neon' else '#e4a2ff'
        if self.style != 'minimal':
            gradient = QLinearGradient(0, 0, 316, h)
            gradient.setColorAt(0, QColor(22,22,22,245) if self.style=='dotline' else QColor(27, 45, 69, 225))
            gradient.setColorAt(1, QColor(16,16,16,245) if self.style=='dotline' else QColor(15, 23, 42, 195))
            p.setBrush(gradient)
            p.setPen(QPen(QColor(170, 220, 255, 100), 1))
            p.drawRoundedRect(QRectF(1, 1, 314, h-2), 22, 22)
            if self.style == 'neon':
                for spread, alpha in [(5, 12), (3, 28), (1, 90)]:
                    color = QColor(accent)
                    color.setAlpha(alpha)
                    p.setPen(QPen(color, spread))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.drawRoundedRect(QRectF(2, 2, 312, h-4), 22, 22)
        if self.enabled:
            text = now.strftime('%H:%M:%S' if self.seconds else '%H:%M')
            if self.style=='dotline':draw_time(p,QRectF(18,16,280,68),text)
            else:self.text(p, QRectF(18, 16, 280, 68), text, 35 if self.seconds else 43, '#f3f8ff')
            self.text(p, QRectF(18, 87, 280, 32),
                      f'{DAYS[now.weekday()]}, {now.day} {MONTHS[now.month-1]}', 12, accent)
        if focus.started:
            top = 139 if self.enabled else 22
            state = 'ФОКУС' if focus.phase == 'focus' else 'ПЕРЕРВА'
            if focus.remaining <= 0:
                state = 'ЧАС ПЕРЕПОЧИТИ' if focus.phase == 'focus' else 'ПЕРЕРВА ЗАВЕРШЕНА'
            elif focus.deadline is None:
                state += ' · ПАУЗА'
            self.text(p, QRectF(20, top, 175, 38), state, 10, accent)
            self.text(p, QRectF(190, top, 106, 38), focus.label(), 22, '#ffffff')
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 28))
            p.drawRoundedRect(QRectF(22, top+48, 272, 4), 2, 2)
            p.setBrush(QColor(accent))
            p.drawRoundedRect(QRectF(22, top+48, 272*focus.remaining/focus.duration, 4), 2, 2)
        p.restore()

    @staticmethod
    def text(p, rect, text, size, color):
        font = QFont('Sans Serif')
        font.setPointSizeF(size)
        font.setBold(True)
        p.setFont(font)
        # A small shadow keeps the minimal style legible on bright backgrounds.
        p.setPen(QColor(0, 0, 0, 150))
        p.drawText(rect.translated(1, 2), Qt.AlignmentFlag.AlignCenter, text)
        p.setPen(QColor(color))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
