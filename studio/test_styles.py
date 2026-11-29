import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_QUICK_BACKEND'] = 'software'
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QSettings, QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtQuickWidgets import QQuickWidget
from styles import BUILTINS, StyleLibrary, validate, capture


class StyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_library_roundtrip_and_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'test.ini'), QSettings.Format.IniFormat)
            library = StyleLibrary(settings)
            data = library.get('Сакура')
            data['widget']['x'] = 70
            self.assertEqual(BUILTINS['Сакура']['widget']['x'], 3)
            library.save('Мій рожевий вечір', data)
            restored = StyleLibrary(settings)
            self.assertEqual(restored.get('Мій рожевий вечір')['widget']['x'], 70)
            with self.assertRaises(ValueError):
                library.save('Сакура', data)
            data['speed'] = float('nan')
            with self.assertRaises(ValueError):
                validate(data)
            restored.remove('Мій рожевий вечір')
            self.assertEqual(StyleLibrary(settings).custom, {})

    def test_style_application_and_undo_updates_controls(self):
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'test.ini'), QSettings.Format.IniFormat)
            with patch('main.QSettings', return_value=settings):
                c = Controller(self.app)
                before = capture(c)
                c.open_customization()
                self.app.processEvents()
                panel = c.customization
                panel.styles_page.selector.setCurrentText('Сакура')
                panel.styles_page.use_style()
                self.assertEqual(c.mode, 'spring')
                self.assertEqual(c.tint, '#ffc1dc')
                self.assertTrue(c.widgets.enabled)
                self.assertEqual(panel.particle_speed.value(), 65)
                self.assertEqual(panel.widget_style.currentData(), 'minimal')
                self.assertTrue(c.mode_actions['spring'].isChecked())
                self.assertEqual(panel.scene.currentData(), 'sakura')
                panel.styles_page.undo()
                self.assertEqual(capture(c), before)
                panel.hide()
                c.timer.stop()
                c.calendar_timer.stop()
                c.tray.hide()
                for window in c.windows:
                    window.close()
                panel.deleteLater()

    def test_warm_scenes_load_and_render(self):
        widget = QQuickWidget()
        widget.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        widget.resize(640, 360)
        source = Path(__file__).with_name('wallpaper')/'contents/ui/Scene.qml'
        widget.setSource(QUrl.fromLocalFile(str(source)))
        self.assertEqual(widget.status(), QQuickWidget.Status.Ready, [e.toString() for e in widget.errors()])
        widget.show()
        for mode in ['sunset', 'sakura']:
            widget.rootObject().setProperty('mode', mode)
            self.app.processEvents()
            self.assertFalse(widget.grabFramebuffer().isNull())
        widget.rootObject().setProperty('paused', True)
        widget.close()


if __name__ == '__main__':
    unittest.main()
