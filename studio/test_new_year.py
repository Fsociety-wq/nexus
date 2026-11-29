import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import sys
import types
import unittest
from datetime import datetime
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter
from new_year import NewYearShow, holiday_elapsed


class FakeSound:
    def __init__(self): self.plays = 0
    def setSource(self, value): pass
    def setVolume(self, value): pass
    def setMuted(self, value): pass
    def play(self): self.plays += 1
    def stop(self): pass


class ShowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_calendar_boundaries(self):
        for stamp, expected in [('2026-12-31T23:58:59', None),
                                ('2026-12-31T23:59:00', 0),
                                ('2026-12-31T23:59:50', 50),
                                ('2027-01-01T00:00:00', 60),
                                ('2027-01-01T00:00:44', 104),
                                ('2027-01-01T00:00:45', None),
                                ('2026-11-25T23:59:30', None)]:
            self.assertEqual(holiday_elapsed(datetime.fromisoformat(stamp)), expected)

    def test_music_and_preview_end(self):
        with patch.dict(sys.modules, {'PySide6.QtMultimedia': types.SimpleNamespace(QSoundEffect=FakeSound)}):
            show = NewYearShow()
            show.preview(100)
            now = datetime(2026, 11, 25)
            show.update(now, 149.9)
            self.assertIsNone(show.player)
            show.update(now, 150)
            self.assertEqual(show.player.plays, 1)
            show.update(now, 151)
            self.assertEqual(show.player.plays, 1)
            show.update(now, 160)
            self.assertEqual(show.elapsed, 60)
            show.update(now, 205)
            self.assertIsNone(show.elapsed)
            self.assertIsNone(show.preview_clock)

    def test_render_key_frames(self):
        show = NewYearShow()
        for size in [(1280, 800), (640, 480)]:
            for elapsed in [0, 49, 50, 59.9, 60, 62, 75, 103]:
                image = QImage(*size, QImage.Format.Format_ARGB32_Premultiplied)
                image.fill(0)
                painter = QPainter(image)
                show.elapsed = elapsed
                show.draw(painter, *size)
                painter.end()
                self.assertNotEqual(image.pixelColor(size[0]//2, size[1]//2).alpha(), 0)
                if size == (1280, 800) and elapsed == 62:
                    image.save('/tmp/seasonal-new-year-preview.png')


if __name__ == '__main__':
    unittest.main()
