#!/usr/bin/env python3
"""Seasonal desktop particles for Linux / KDE, with a tray control menu."""
import os
import sys
import math
import random
import signal
import subprocess
import time
from datetime import date, datetime
from pathlib import Path

from overlay_backend import choose_backend,NativeLayer,frame_budget
from PySide6.QtCore import QSettings
_backend_preferences=QSettings('SeasonalOverlay','SeasonalOverlay')
_backend_env=dict(os.environ)
_backend_env.setdefault('SEASONAL_OVERLAY_BACKEND',str(_backend_preferences.value('overlay_backend','auto')))
OVERLAY_BACKEND=choose_backend(sys.argv,_backend_env)
# Set before QApplication; layer-shell is opted into only for effect windows.
if os.environ.get('QT_QPA_PLATFORM') not in ('offscreen','minimal'):
    os.environ['QT_QPA_PLATFORM']='wayland' if OVERLAY_BACKEND=='hyprland' else 'xcb'
from PySide6.QtCore import Qt, QTimer, QSettings, QElapsedTimer, QLockFile, QStandardPaths
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QIcon, QPixmap, QAction, QActionGroup
from PySide6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu, QMessageBox

from holiday_calendar import HolidayCalendar
from holiday_catalog import SCENES as HOLIDAY_SCENES, LABELS as HOLIDAY_LABELS, PACKS as HOLIDAY_PACKS, QUALITY as HOLIDAY_QUALITY
from holiday_renderer import HolidayRenderer
from auto_playback import AutoPlayback
from monitor_profiles import MonitorProfiles
from screen_accents import ScreenAccents
from new_year import NewYearShow
from customize import Stickers, Customization
from kde_appearance import KDEAppearance
from glass import GlassManager
from desktop_widgets import DesktopWidgets
from particle_effects import EXTRA_LABELS, advance as advance_extra, paint as paint_extra

LABELS = {'auto': 'Автоматично · сезони та свята', 'winter': '❄ Зима · сніг',
          'spring': '🌸 Весна · сакура', 'summer': '✨ Літо · світлячки',
          'autumn': '🍂 Осінь · листя', 'hearts': '♥ День закоханих',
          'halloween': '🎃 Гелловін', 'festive': '✦ Різдво та Новий рік'}
LABELS.update(EXTRA_LABELS)
LABELS.update(HOLIDAY_LABELS)


def season(today=None):
    today = today or date.today()
    m, d = today.month, today.day
    if (m == 12 and d >= 20) or (m == 1 and d <= 7):
        return 'festive'
    if m == 2 and d == 14:
        return 'hearts'
    if m == 10 and d >= 25:
        return 'halloween'
    return {12: 'winter', 1: 'winter', 2: 'winter', 3: 'spring', 4: 'spring',
            5: 'spring', 6: 'summer', 7: 'summer', 8: 'summer',
            9: 'autumn', 10: 'autumn', 11: 'autumn'}[m]


class Overlay(QWidget):
    def __init__(self, screen, controller):
        super().__init__(None, Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Window |
                         Qt.WindowType.WindowTransparentForInput |
                         Qt.WindowType.WindowDoesNotAcceptFocus)
        self.controller = controller
        self.screen = screen
        # KWin hides utility windows in Show Desktop mode. A dock remains
        # above Plasma's desktop layer. Set before creating the native window;
        # no struts are set, so this overlay reserves no desktop space.
        if controller.native_layer is None:self.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDock)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setGeometry(screen.geometry())
        screen.geometryChanged.connect(self.geometry_changed)
        self.particles = []
        self.holiday_engine=None
        self.holiday_identity=None
        self.reset()
        if controller.native_layer is not None:
            self.winId()
            self.windowHandle().setScreen(screen)
            controller.native_layer.attach(self.windowHandle(),screen)
        self.show()

    def geometry_changed(self,geometry):
        self.setGeometry(geometry)
        self.reset()

    def particle(self, initial=False):
        return dict(x=random.uniform(0, max(1, self.width())),
                    y=random.uniform(0, max(1, self.height())) if initial else -30,
                    size=random.uniform(3, 9), speed=random.uniform(22, 65),
                    phase=random.uniform(0, math.tau), angle=random.uniform(0, 360),
                    spin=random.uniform(-35, 35), tint=random.random())

    def ensure_holiday(self,mode,force=False):
        options=self.controller.holidays
        message=self.controller.holiday_message(self.screen)
        identity=(mode,options.quality,options.intensity,self.controller.density,message,self.controller.tint,self.width(),self.height())
        if force or identity!=self.holiday_identity:
            self.holiday_engine=HolidayRenderer(mode,options.quality,options.intensity,self.controller.density,message,tint=self.controller.tint)
            self.holiday_engine.reset(self.width(),self.height());self.holiday_identity=identity
        return self.holiday_engine

    def reset(self):
        mode=self.controller.effect_mode(self.screen)
        if mode in HOLIDAY_SCENES:
            self.particles=[];self.ensure_holiday(mode,True);return
        self.holiday_engine=None;self.holiday_identity=None
        count = max(12, int(self.width() * self.height() / 23000 * self.controller.density))
        self.particles = [self.particle(True) for _ in range(min(count, 400))]

    def tick(self, dt, repaint=True):
        dt *= self.controller.speed
        mode = self.controller.effect_mode(self.screen)
        if mode in HOLIDAY_SCENES:
            if self.controller.effect_enabled(self.screen):self.ensure_holiday(mode).tick(dt)
            if repaint:self.update()
            return
        for p in self.particles if self.controller.effect_enabled(self.screen) else ():
            if advance_extra(p, mode, dt, self.width(), self.height()):
                continue
            p['phase'] += dt
            p['x'] += (math.sin(p['phase']) * 13 + (7 if mode != 'summer' else 0)) * dt
            p['y'] += p['speed'] * dt * (0.18 if mode == 'summer' else 1)
            p['angle'] += p['spin'] * dt
            if p['y'] > self.height() + 30:
                p.update(self.particle())
            if p['x'] > self.width() + 30:
                p['x'] = -20
            elif p['x'] < -30:
                p['x'] = self.width() + 20
        if repaint:self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        mode = self.controller.effect_mode(self.screen)
        painter.setOpacity(self.controller.effect_opacity)
        if mode in HOLIDAY_SCENES and self.controller.effect_enabled(self.screen):
            self.ensure_holiday(mode).draw(painter,self.width(),self.height())
        for p in self.particles if self.controller.effect_enabled(self.screen) and mode not in HOLIDAY_SCENES else ():
            painter.save()
            painter.translate(p['x'], p['y'])
            if mode not in ('rain', 'meteors', 'matrix'):
                painter.rotate(p['angle'])
            s = p['size']
            if paint_extra(painter, p, mode, self.particle_color):
                pass
            elif mode in ('winter', 'festive'):
                color = self.particle_color('#ffe6a1' if mode == 'festive' and p['tint'] > .75 else '#edf6ff')
                color.setAlphaF(.35 + .5 * p['tint'])
                painter.setBrush(color)
                painter.drawEllipse(-s/3, -s/3, s*2/3, s*2/3)
                if s > 7:
                    painter.setPen(QPen(color, 1))
                    for angle in (0, 60, 120):
                        painter.save()
                        painter.rotate(angle)
                        painter.drawLine(0, -int(s), 0, int(s))
                        painter.restore()
            elif mode == 'summer':
                alpha = .35 + .6 * (math.sin(p['phase'] * 1.6) + 1) / 2
                for radius, opacity in ((2.4, .035), (1.4, .10), (.45, .9)):
                    color = self.particle_color('#eeff9b')
                    color.setAlphaF(alpha * opacity)
                    painter.setBrush(color)
                    r = s * radius
                    painter.drawEllipse(-r, -r, r*2, r*2)
            elif mode == 'hearts':
                painter.setBrush(self.particle_color('#f584a8'))
                path = QPainterPath()
                path.moveTo(0, s)
                path.cubicTo(-2*s, -s/3, -s/2, -1.5*s, 0, -s/3)
                path.cubicTo(s/2, -1.5*s, 2*s, -s/3, 0, s)
                painter.drawPath(path)
            else:
                palette = {'spring': ['#ffd2e3', '#f5a8c7', '#ffe6ed'],
                           'autumn': ['#eab348', '#db7c32', '#f6cd64'],
                           'halloween': ['#ed8c2f', '#aa76c7', '#e5ad40']}[mode]
                color = self.particle_color(palette[int(p['tint'] * 3) % 3])
                color.setAlpha(205)
                painter.setBrush(color)
                path = QPainterPath()
                path.moveTo(0, -s)
                path.cubicTo(s*1.3, -s*.4, s*.7, s*.8, 0, s)
                path.cubicTo(-s*.8, s*.3, -s*.7, -s*.4, 0, -s)
                painter.drawPath(path)
                if mode != 'spring':
                    painter.setPen(QPen(QColor('#946127'), .6))
                    painter.drawLine(0, -int(s*.6), 0, int(s*.8))
            painter.restore()

        painter.setOpacity(1)
        if self.controller.overlay_backend!='hyprland':self.controller.accents.draw(painter,self.geometry(),time.monotonic())
        self.controller.stickers.draw(painter, self.width(), self.height())
        self.controller.widgets.draw(painter, self.width(), self.height())
        self.controller.new_year.draw(painter, self.width(), self.height())

    def particle_color(self, default):
        return QColor(self.controller.tint or default)


class Controller:
    def __init__(self, app):
        self.app = app
        self.overlay_backend=OVERLAY_BACKEND if app.platformName() not in ('offscreen','minimal') else 'compat'
        self.native_layer=NativeLayer() if OVERLAY_BACKEND=='hyprland' and app.platformName()=='wayland' else None
        self.settings = QSettings('SeasonalOverlay', 'SeasonalOverlay')
        self.holidays=HolidayCalendar(self.settings)
        self.monitors = MonitorProfiles(self.settings)
        self.mode = self.settings.value('mode', 'auto')
        if self.mode not in LABELS:
            self.mode = 'auto'
        self.density = float(self.settings.value('density', 1.0))
        self.current = self.automatic_mode() if self.mode == 'auto' else self.mode
        self.speed = float(self.settings.value('speed', 1.))
        self.effect_opacity = float(self.settings.value('effect_opacity', 1.))
        self.effects_enabled = self.settings.value('effects_enabled', True, type=bool)
        self.tint = str(self.settings.value('tint', ''))
        self.stickers = Stickers(self.settings)
        self.accents = ScreenAccents(self.settings)
        self.glass = GlassManager(app)
        self.appearance = KDEAppearance(app)
        app.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.svg"))))
        self.widgets = DesktopWidgets(self.settings)
        self.customization = None
        self.paused = False
        self.windows = []
        self.new_year = NewYearShow()
        self.tray = QSystemTrayIcon(QIcon(str(Path(__file__).with_name('icon.svg'))), app)
        self.menu = QMenu()
        self.menu.addAction('✦ Студія кастомізації…', self.open_customization)
        focus_menu = self.menu.addMenu('◷ Таймер фокусу')
        focus_menu.addAction('Фокус · 25 хвилин', lambda: self.widgets.focus.start(25))
        focus_menu.addAction('Перерва · 5 хвилин', lambda: self.widgets.focus.start(5, 'break'))
        focus_menu.addAction('Пауза / продовжити', self.widgets.focus.toggle_pause)
        focus_menu.addAction('Прибрати таймер', self.widgets.focus.reset)
        title = self.menu.addAction('Пори року · оверлей робочого столу')
        title.setEnabled(False)
        self.menu.addSeparator()
        group = QActionGroup(self.menu)
        self.mode_actions = {}
        holiday_menu=self.menu.addMenu('Святкові сцени')
        holiday_menu.addAction('Відкрити бібліотеку…',self.open_holidays)
        holiday_menus={pack:holiday_menu.addMenu(name) for pack,name in HOLIDAY_PACKS.items()}
        for key, label in LABELS.items():
            target=holiday_menus[HOLIDAY_SCENES[key].pack] if key in HOLIDAY_SCENES else self.menu
            action = target.addAction(label)
            action.setCheckable(True)
            self.mode_actions[key] = action
            action.setChecked(self.mode == key)
            group.addAction(action)
            action.triggered.connect(lambda checked=False, key=key: self.set_mode(key))
        density_menu = self.menu.addMenu('Кількість частинок')
        density_group = QActionGroup(density_menu)
        for label, value in [('Мало', .5), ('Звичайно', 1.), ('Багато', 2.)]:
            action = density_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(self.density == value)
            density_group.addAction(action)
            action.triggered.connect(lambda checked=False, value=value: self.set_density(value))
        self.menu.addSeparator()
        self.menu.addAction('✦ Переглянути новорічне шоу (60 секунд)',
                            lambda: self.new_year.preview(time.monotonic()))
        self.menu.addAction('Зупинити перегляд шоу', self.new_year.stop)
        mute = self.menu.addAction('Без звуку')
        mute.setCheckable(True)
        mute.setChecked(self.settings.value('muted', False, type=bool))
        self.new_year.set_muted(mute.isChecked())
        mute.toggled.connect(self.set_muted)
        pause = self.menu.addAction('Пауза')
        pause.setCheckable(True)
        pause.toggled.connect(self.pause)
        self.menu.addAction('Вихід', app.quit)
        self.tray.activated.connect(lambda reason: self.open_customization()
                                    if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)
        self.tray.setContextMenu(self.menu)
        self.tray.setToolTip('Пори року — керування правою кнопкою')
        self.tray.show()
        for screen in app.screens():
            self.add_screen(screen)
        app.screenAdded.connect(self.add_screen)
        app.screenRemoved.connect(self.remove_screen)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.fps = max(15, min(60, int(self.settings.value('fps', 30))))
        self.timer.start(round(1000/self.fps))
        self.calendar_timer = QTimer()
        self.calendar_timer.timeout.connect(self.check_calendar)
        self.calendar_timer.start(60000)
        self.autoplay=AutoPlayback(self.settings,app)
        self.autoplay.changed.connect(self.update_auto_pause)
        app.aboutToQuit.connect(self.autoplay.shutdown)

    def set_fps(self, fps):
        self.fps = max(15, min(60, int(fps)))
        self.settings.setValue('fps', self.fps)
        self.timer.setInterval(round(1000/self.fps))

    def open_customization(self):
        if self.customization is None:
            self.customization = Customization(self)
        self.customization.show()
        self.customization.raise_()
        self.customization.activateWindow()

    def open_holidays(self):
        self.open_customization()
        self.customization.open_section(15)

    def automatic_mode(self,today=None):
        today=today or date.today()
        return self.holidays.scene_for(today) or season(today)

    def holiday_message(self,screen=None):
        profile=self.monitors.get(screen.name())['mode'] if screen else 'inherit'
        automatic=self.mode=='auto' if profile=='inherit' else profile=='auto'
        return self.holidays.message_for(date.today()) if automatic else self.holidays.greeting

    def set_muted(self, muted):
        self.new_year.set_muted(muted)
        self.settings.setValue('muted', muted)

    def add_screen(self, screen):
        window = Overlay(screen, self)
        window.setVisible(not self.effectively_paused)
        self.windows.append(window)

    def remove_screen(self, screen):
        for window in self.windows[:]:
            if window.screen is screen:
                self.windows.remove(window)
                window.close()
                window.deleteLater()

    def set_mode(self, mode):
        self.mode = mode
        if hasattr(self, 'mode_actions'):
            self.mode_actions[mode].setChecked(True)
        self.current = self.automatic_mode() if mode == 'auto' else mode
        self.settings.setValue('mode', mode)
        for window in self.windows:
            window.reset()

    def set_density(self, value):
        self.density = value
        self.settings.setValue('density', value)
        for window in self.windows:
            window.reset()

    @property
    def effectively_paused(self):
        return self.paused or (hasattr(self,'autoplay') and self.autoplay.active)

    def effect_mode(self,screen):
        mode=self.monitors.get(screen.name())['mode']
        return self.current if mode=='inherit' else self.automatic_mode() if mode=='auto' else mode

    def effect_enabled(self,screen):
        return self.effects_enabled and self.monitors.get(screen.name())['enabled']

    def update_auto_pause(self):
        paused=self.effectively_paused
        self.stickers.pause(paused)
        if paused:self.accents.clear()
        self.timer.setInterval(1000 if paused else round(1000/self.fps))
        for window in self.windows:window.setVisible(not paused)
        reason=self.autoplay.reason() if hasattr(self,'autoplay') else ''
        self.tray.setToolTip('Пори року · '+('пауза' if self.paused else 'автопауза: '+reason if reason else 'працює'))

    def pause(self, paused):
        self.paused=bool(paused)
        self.update_auto_pause()

    def check_calendar(self):
        if self.mode == 'auto' and self.current != self.automatic_mode():
            self.set_mode('auto')

    def tick(self):
        dt = min(self.clock.restart() / 1000, .1)
        now=time.monotonic()
        paused=self.effectively_paused
        self.new_year.update(datetime.now(), now, paused)
        if self.widgets.focus.tick():
            message = ('Час перепочити! Встань, потягнися, випий води.'
                       if self.widgets.focus.phase == 'focus' else 'Перерва завершена. Можна повертатися до справ.')
            self.tray.showMessage('Пори року · Таймер', message,
                                  QSystemTrayIcon.MessageIcon.Information, 7000)
        if not paused and self.overlay_backend!='hyprland':self.accents.update(now)
        particles=any(self.effect_enabled(window.screen) for window in self.windows)
        animated=not paused and (particles or bool(self.stickers.items) or self.new_year.elapsed is not None or (self.overlay_backend!='hyprland' and self.accents.mode!='off'))
        fps=min((frame_budget(self.fps,self.overlay_backend,window.geometry(),window.devicePixelRatioF()) for window in self.windows),default=self.fps)
        if any(self.effect_mode(window.screen) in HOLIDAY_SCENES and self.effect_enabled(window.screen) for window in self.windows):
            fps=min(fps,HOLIDAY_QUALITY[self.holidays.quality]['fps'])
        interval=round(1000/fps) if animated else 1000
        if self.timer.interval()!=interval:self.timer.setInterval(interval)
        repaint=(bool(self.stickers.items) or self.new_year.elapsed is not None
            or self.accents.dirty or int(now)!=getattr(self,'_overlay_second',None))
        self._overlay_second=int(now)
        if not paused:
            for window in self.windows:
                window.tick(dt,repaint=repaint or self.effect_enabled(window.screen))


def main():
    if OVERLAY_BACKEND=='hyprland' and not os.environ.get('WAYLAND_DISPLAY') and os.environ.get('QT_QPA_PLATFORM') not in ('offscreen','minimal'):
        print('Режим Hyprland потрібно запускати всередині сеансу Wayland. Для сумісного режиму: ./run.sh --compat-overlay',file=sys.stderr);return 2
    app = QApplication(sys.argv)
    app.setApplicationName('SeasonalStudio')
    app.setQuitOnLastWindowClosed(False)
    runtime = Path.home() / '.cache' / 'seasonal-overlay'
    runtime.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(runtime / 'instance.lock'))
    if not lock.tryLock(100):
        (runtime/'open-studio.request').write_text('open')
        print('Студія вже працює. Надіслано запит на відкриття вікна.')
        return 0
    request = runtime/'open-studio.request'
    request.unlink(missing_ok=True)
    try:controller = Controller(app)
    except (OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
        message='Не вдалося запустити оверлей: '+str(exc)+'\nСумісний режим: ./run.sh --compat-overlay --studio'
        print(message,file=sys.stderr)
        if app.platformName() not in ('offscreen','minimal'):QMessageBox.critical(None,'Режим оверлею недоступний',message)
        return 2
    request_timer = QTimer(app)
    def handle_open_request():
        if request.exists():
            request.unlink(missing_ok=True)
            controller.open_customization()
    request_timer.timeout.connect(handle_open_request)
    request_timer.start(500)
    if '--studio' in sys.argv:
        QTimer.singleShot(0, controller.open_customization)
    app.aboutToQuit.connect(controller.new_year.stop)
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    if '--smoke-test' in sys.argv:
        QTimer.singleShot(1800, app.quit)
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
