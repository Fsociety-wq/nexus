"""New Year timeline, original bell arrangement of the traditional Shchedryk motif."""
import math
import random
import struct
import wave
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import QRectF, Qt, QUrl
from PySide6.QtGui import QColor, QFont, QPainterPath, QPen, QRadialGradient

COLORS = ['#ffe4a0', '#ff8abd', '#8de8ff', '#b2ffa1', '#c1acff']
WISHES = [
    'Миру, здоров’я, любові й тепла у твоєму домі!',
    'Нехай мрії здійснюються, а поруч будуть свої люди.',
    'Більше щасливих моментів і приємних несподіванок!',
    'Нехай баги зникають, а FPS тільки зростає :)',
    'Олів’є +100 • Удача +1000 • Настрій: святковий',
    'Загадай бажання. Цього року все вийде!',
]


def holiday_elapsed(now):
    """Seconds since local Dec 31 23:59; only return the 105-second show window."""
    if now.month == 12 and now.day == 31:
        start = now.replace(hour=23, minute=59, second=0, microsecond=0)
    elif now.month == 1 and now.day == 1:
        start = now.replace(year=now.year-1, month=12, day=31, hour=23,
                            minute=59, second=0, microsecond=0)
    else:
        return None
    elapsed = (now-start).total_seconds()
    return elapsed if 0 <= elapsed < 105 else None


def make_music(path):
    """Synthesize our own bells; no downloaded recording or external player."""
    rate, duration = 22050, 44
    samples = [0.] * (rate * duration)
    motif = [71, 70, 71, 68]
    for beat in range(160):
        start = beat * .25
        note = motif[beat % 4] + (12 if beat >= 40 and (beat//16) % 2 else 0)
        notes = [(note, .18)]
        if beat % 4 == 0:
            notes += [(n, .065) for n in ([44, 56, 59, 63] if (beat//16)%2 == 0 else [40, 52, 56, 59])]
        for midi, gain in notes:
            freq = 440 * 2**((midi-69)/12)
            for i in range(int(rate * 1.3)):
                t = i/rate
                idx = int(start*rate)+i
                if idx >= len(samples):
                    break
                env = min(1., t/.008) * math.exp(-4*t)
                value = (math.sin(math.tau*freq*t) + .28*math.sin(math.tau*freq*2*t)
                         + .1*math.sin(math.tau*freq*3*t))
                samples[idx] += gain * env * value
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        out.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, s))*26000)) for s in samples))


class NewYearShow:
    def __init__(self):
        self.elapsed = None
        self.preview_clock = None
        self.year = datetime.now().year + 1
        self.player = None
        self.audio_attempted = False
        self.muted = False
        rng = random.Random(2027)
        self.confetti = [(rng.random(), rng.random(), rng.uniform(30, 110),
                          rng.uniform(0, math.tau), rng.choice(COLORS)) for _ in range(160)]
        self.bursts = [(rng.uniform(.12, .88), rng.uniform(.15, .60), rng.choice(COLORS),
                        rng.uniform(0, 2)) for _ in range(9)]

    def preview(self, monotonic):
        self.stop()
        self.preview_clock = monotonic
        self.year = datetime.now().year + 1

    def stop(self):
        if self.player:
            self.player.stop()
        self.elapsed = None
        self.preview_clock = None
        self.audio_attempted = False

    def set_muted(self, value):
        self.muted = value
        if self.player:
            self.player.setMuted(value)

    def update(self, now, monotonic, paused=False):
        elapsed = monotonic-self.preview_clock if self.preview_clock is not None else holiday_elapsed(now)
        if self.preview_clock is None:
            self.year = now.year+1 if now.month == 12 else now.year
        if elapsed is not None and elapsed >= 105:
            self.stop()
            return
        self.elapsed = None if paused else elapsed
        if self.elapsed is not None and self.elapsed >= 50 and not self.audio_attempted:
            self.audio_attempted = True
            try:
                from PySide6.QtMultimedia import QSoundEffect
                self.player = QSoundEffect()
                self.player.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name('shchedryk.wav'))))
                self.player.setVolume(.45)
                self.player.setMuted(self.muted)
                self.player.play()
            except (ImportError, RuntimeError) as exc:
                print(f'Звук недоступний: {exc}', flush=True)
        if (paused or elapsed is None) and self.player:
            self.player.stop()
        if elapsed is None:
            self.audio_attempted = False

    def draw(self, p, width, height):
        t = self.elapsed
        if t is None:
            return
        p.save()
        # Soft vignette keeps the desktop visible around the central greeting.
        gradient = QRadialGradient(width/2, height/2, max(width, height)*.58)
        gradient.setColorAt(0, QColor(10, 17, 40, 195))
        gradient.setColorAt(1, QColor(10, 17, 40, 0))
        p.fillRect(QRectF(0, 0, width, height), gradient)
        scale = min(width/1200, height/800)
        cx, cy = width/2, height*.43
        if t < 60:
            remain = max(1, math.ceil(60-t))
            pulse = 1 + (.07 * math.exp(-5*(t % 1)) if remain <= 10 else 0)
            radius = 116*scale*pulse
            p.setPen(QPen(QColor('#ffffff'), 2*scale))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setOpacity(.18)
            p.drawEllipse(QRectF(cx-radius, cy-radius, radius*2, radius*2))
            p.setOpacity(1)
            p.setPen(QPen(QColor('#ffe1a0'), 5*scale, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(QRectF(cx-radius, cy-radius, radius*2, radius*2), 90*16, -int((60-t)/60*360*16))
            self.text(p, QRectF(0, cy-85*scale, width, 160*scale), str(remain), 90*scale*pulse, '#fff0cb')
            self.text(p, QRectF(0, cy-190*scale, width, 55*scale), 'НОВИЙ РІК УЖЕ БЛИЗЬКО', 22*scale, '#ffe1a0')
            subtitle = 'Загадай бажання…' if remain <= 10 else 'Ще трішки — і почнеться нова історія'
            self.text(p, QRectF(0, cy+150*scale, width, 65*scale), subtitle, 21*scale, '#e6edff')
        else:
            age = t-60
            fade = min(1, age/1.1, (45-age)/3)
            p.setOpacity(max(0, fade))
            for j, (x, y, color, offset) in enumerate(self.bursts):
                life = (age + offset) % 3
                radius = life * 95 * scale
                alpha = max(0, 1-life/3)
                c = QColor(color)
                c.setAlphaF(alpha*.85)
                p.setPen(QPen(c, 2*scale))
                for ray in range(32):
                    a = ray*math.tau/32 + j
                    x0, y0 = x*width, y*height
                    p.drawLine(int(x0+math.cos(a)*radius*.8), int(y0+math.sin(a)*radius*.8+life*life*12),
                               int(x0+math.cos(a)*radius), int(y0+math.sin(a)*radius+life*life*12))
            p.setPen(Qt.PenStyle.NoPen)
            for x, y, speed, phase, color in self.confetti:
                p.save()
                p.translate((x*width+math.sin(age+phase)*40) % width,
                            (y*height+age*speed) % (height+40)-20)
                p.rotate(age*70+phase*90)
                p.setBrush(QColor(color))
                p.drawRoundedRect(QRectF(-3*scale, -6*scale, 6*scale, 12*scale), 1, 1)
                p.restore()
            self.text(p, QRectF(0, cy-140*scale, width, 90*scale), 'З НОВИМ РОКОМ!', 46*scale, '#ffe6a8')
            self.text(p, QRectF(0, cy-50*scale, width, 145*scale), str(self.year), 102*scale, '#ffffff')
            wish = WISHES[min(len(WISHES)-1, int(age/7))]
            self.text(p, QRectF(width*.08, cy+120*scale, width*.84, 100*scale), wish, 23*scale, '#e8efff')
        p.restore()

    @staticmethod
    def text(p, rect, text, size, color):
        font = QFont('Sans Serif')
        font.setPointSizeF(max(8, size))
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor(color))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, text)
