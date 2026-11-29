import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_QUICK_BACKEND'] = 'software'
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from PySide6.QtCore import QSettings, QUrl
from PySide6.QtGui import QImage, QPainter
from PySide6.QtQml import QQmlComponent, QQmlEngine, QQmlPropertyMap
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QApplication
from customize import Stickers, wallpaper_script, PLUGIN


class CustomizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_gif_persistence_and_position(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cat.gif'
            frames = [Image.new('RGBA', (32, 16), color) for color in ['red', 'blue']]
            frames[0].save(path, save_all=True, append_images=frames[1:], duration=80, loop=0)
            settings = QSettings(str(Path(directory)/'settings.ini'), QSettings.Format.IniFormat)
            stickers = Stickers(settings)
            stickers.add(dict(path=str(path), x=100, y=100, size=100, opacity=100))
            stickers.items[0][1].jumpToFrame(0)
            image = QImage(400, 300, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            stickers.draw(painter, 400, 300)
            painter.end()
            self.assertGreater(image.pixelColor(350, 275).alpha(), 0)
            self.assertEqual(image.pixelColor(20, 20).alpha(), 0)
            restored = Stickers(settings)
            self.assertEqual(restored.items[0][0]['x'], 100)
            restored.pause(True)
            self.assertEqual(restored.items[0][1].state().name, 'Paused')
            restored.remove(0)
            self.assertEqual(json.loads(settings.value('stickers')), [])
            for _, movie in stickers.items:
                movie.stop()

    def test_plasma_apply_restore_and_filename_escaping(self):
        source = 'file:///tmp/котик " test\\name.gif'
        scripts = [wallpaper_script('gif', source, 1.2), wallpaper_script('rain'),
                   wallpaper_script('', paused=True), wallpaper_script('', restore=True)]
        program = '''
        const assert = require('assert');
        const plugin = %s;
        let store = {};
        var d = {wallpaperPlugin:'org.kde.image', currentConfigGroup:[],
            writeConfig(k,v) {store[JSON.stringify(this.currentConfigGroup)+k]=v;},
            readConfig(k,f) {return store[JSON.stringify(this.currentConfigGroup)+k] ?? f;}};
        function currentActivity(){return "active";}
        function desktopsForActivity(id){assert.equal(id,"active"); return [d];} function print(){}
        const scripts=%s;
        eval(scripts[0]);
        assert.equal(d.wallpaperPlugin, plugin);
        assert.equal(d.readConfig('Source'), %s);
        eval(scripts[1]);
        assert.equal(d.readConfig('OriginalPlugin'), 'org.kde.image');
        assert.equal(d.readConfig('Scene'), 'rain');
        eval(scripts[2]); assert.equal(d.readConfig('Paused'), true);
        eval(scripts[3]); assert.equal(d.wallpaperPlugin,'org.kde.image');
        ''' % (json.dumps(PLUGIN), json.dumps(scripts), json.dumps(source))
        result = subprocess.run(['node', '-e', program], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_scene_and_wallpaper_runtime(self):
        root = Path(__file__).parent / 'wallpaper/contents/ui'
        widget = QQuickWidget()
        widget.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        widget.resize(640, 360)
        widget.setSource(QUrl.fromLocalFile(str(root/'Scene.qml')))
        self.assertEqual(widget.status(), QQuickWidget.Status.Ready,
                         [e.toString() for e in widget.errors()])
        for mode in ['aurora', 'stars', 'rain', 'ocean', 'matrix', 'sakura', 'sunset']:
            widget.rootObject().setProperty('mode', mode)
            widget.rootObject().setProperty('elapsed', 3.)
            self.app.processEvents()
        widget.rootObject().setProperty('paused', True)
        # Exercise the actual wrapper with a stand-in for the Plasma host config.
        source = (root/'main.qml').read_text().replace('import org.kde.plasma.plasmoid', '')
        source = source.replace('WallpaperItem {', '''Item {
          property var configuration: testConfiguration
        ''', 1)
        engine = QQmlEngine()
        config = QQmlPropertyMap()
        for key, value in dict(Scene='aurora', Source='', Speed=1., Paused=False).items():
            config.insert(key, value)
        engine.rootContext().setContextProperty('testConfiguration', config)
        component = QQmlComponent(engine)
        component.setData(source.encode(), QUrl.fromLocalFile(str(root/'TestHost.qml')))
        obj = component.create()
        self.assertIsNotNone(obj, [e.toString() for e in component.errors()])
        config.insert('Paused', True)
        self.app.processEvents()
        obj.deleteLater()
        widget.close()

    def test_panel_and_overlay_integration(self):
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'test.ini'), QSettings.Format.IniFormat)
            with patch('main.QSettings', return_value=settings):
                controller = Controller(self.app)
                controller.open_customization()
                self.app.processEvents()
                panel = controller.customization
                panel.change_effect('speed', .5)
                panel.change_effect('tint', '#ff00aa')
                panel.change_effect('effects_enabled', False)
                for window in controller.windows:
                    self.assertFalse(window.grab().isNull())
                self.assertEqual(settings.value('speed', type=float), .5)
                controller.pause(True)
                controller.pause(False)
                panel.hide()
                if panel.preview:
                    self.assertTrue(panel.preview.rootObject().property('paused'))
                controller.timer.stop()
                controller.calendar_timer.stop()
                controller.tray.hide()
                for window in controller.windows:
                    window.close()
                panel.deleteLater()


if __name__ == '__main__':
    unittest.main()
