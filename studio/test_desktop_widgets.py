import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import unittest
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import QSettings
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication
from desktop_widgets import FocusTimer, DesktopWidgets


class WidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_pause_resume_and_completion_once(self):
        now = [100.]
        timer = FocusTimer(lambda: now[0])
        timer.start(1)
        now[0] += 20
        timer.tick()
        self.assertEqual(timer.label(), '00:40')
        timer.toggle_pause()
        now[0] += 100
        self.assertFalse(timer.tick())
        self.assertEqual(timer.label(), '00:40')
        timer.toggle_pause()
        now[0] += 40
        self.assertTrue(timer.tick())
        self.assertFalse(timer.tick())
        timer.toggle_pause()
        self.assertFalse(timer.tick())
        timer.start(5, 'break')
        self.assertEqual(timer.label(), '05:00')
        self.assertEqual(timer.phase, 'break')
        timer.reset()
        self.assertFalse(timer.started)

    def test_persistence_and_rendering(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'settings.ini'), QSettings.Format.IniFormat)
            widgets = DesktopWidgets(settings)
            widgets.configure('enabled', True)
            widgets.configure('x', 100)
            widgets.configure('y', 100)
            widgets.configure('seconds', True)
            restored = DesktopWidgets(settings)
            self.assertTrue(restored.enabled)
            self.assertTrue(restored.seconds)
            self.assertEqual(restored.x, 100)
            self.assertFalse(restored.focus.started)
            for style in ['glass', 'neon', 'minimal']:
                widgets.style = style
                widgets.focus.start(25)
                image = QImage(800, 600, QImage.Format.Format_ARGB32_Premultiplied)
                image.fill(0)
                painter = QPainter(image)
                widgets.draw(painter, 800, 600, datetime(2026, 11, 25, 21, 45))
                painter.end()
                self.assertTrue(any(bytes(image.constBits())[3::4]))
                if style == 'neon':
                    image.save('/tmp/seasonal-clock-preview.png')


if __name__ == '__main__':
    unittest.main()
