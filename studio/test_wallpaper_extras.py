"""Real queue logic and Plasma QML host, with no live desktop changes."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QUICK_BACKEND']='software'
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QSettings,QUrl,QMimeData,QPointF,Qt,QMetaObject
from PySide6.QtGui import QImage,QColor,QDropEvent
from PySide6.QtQml import QQmlEngine,QQmlComponent,QQmlPropertyMap
from PySide6.QtWidgets import QApplication
from wallpaper_extras import build_playlist,parse_playlist,accent_from_image,day_scene
from styles import capture,validate


class WallpaperExtraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        from main import Controller
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.settings=QSettings(str(self.root/'settings.ini'),QSettings.Format.IniFormat)
        with patch('main.QSettings',return_value=self.settings):self.c=Controller(self.app)
        self.c.open_customization();self.panel=self.c.customization
        self.paths=[]
        for index,color in enumerate(['#db3030','#3030db']):
            image=QImage(160,90,QImage.Format.Format_RGB32);image.fill(QColor(color))
            path=self.root/f'{index} " тест.png';image.save(str(path));self.paths.append(str(path))

    def tearDown(self):
        self.c.timer.stop();self.c.calendar_timer.stop();self.c.tray.hide()
        for window in self.c.windows:window.close()
        self.panel.installer_page.poller.stop();self.panel.hide();self.panel.deleteLater()
        self.app.processEvents();self.temp.cleanup()

    def test_queue_roundtrip_validation_style_and_interval(self):
        source=build_playlist(self.paths+[self.paths[0]],7)
        data=parse_playlist(source,True)
        self.assertEqual(len(data['items']),2);self.assertEqual(data['minutes'],7)
        self.assertEqual(QUrl(data['items'][0]['source']).toLocalFile(),self.paths[0])
        style=capture(self.c);style['wallpaper'].update(scene='playlist',source=source)
        self.assertEqual(validate(style)['wallpaper']['source'],source)
        for minutes in [0,1441,True]:
            with self.assertRaises(ValueError):build_playlist(self.paths,minutes)
        remote=json.loads(source);remote['items'][0]['source']='https://example.invalid/photo.png'
        with self.assertRaises(ValueError):parse_playlist(json.dumps(remote))
        Path(self.paths[0]).unlink()
        with self.assertRaises(ValueError):parse_playlist(source,True)

    def test_ui_stages_queue_and_passes_json_without_treating_it_as_a_filename(self):
        p=self.panel;p.playlist_minutes.setValue(12)
        with patch('customize.QFileDialog.getOpenFileNames',return_value=(self.paths,'')):
            p.choose_playlist()
        self.assertEqual(p.scene.currentData(),'playlist')
        self.assertEqual(parse_playlist(p.source)['minutes'],12)
        with patch('customize.shutil.copytree'),patch.object(p,'run_plasma') as apply:
            p.apply_wallpaper()
            self.assertIn('playlist',apply.call_args.args[0])
            self.assertIn('minutes',apply.call_args.args[0])
        p.playlist_minutes.setValue(1);p.refresh_appearance_controls()
        self.assertEqual(p.playlist_minutes.value(),12)
        self.assertIn('2',p.source_label.text())
        p.scene.setCurrentIndex(p.scene.findData('image'))
        with patch.object(p,'run_plasma') as apply:p.apply_wallpaper();apply.assert_not_called()

    def test_color_match_undo_preserves_staged_wallpaper(self):
        p=self.panel;p.use_wallpaper_file(self.paths[0]);before=self.c.tint
        color=accent_from_image(self.paths[0])
        self.assertGreater(QColor(color).red(),QColor(color).blue()*2)
        p.match_photo_color();self.assertEqual(self.c.tint,color)
        self.assertEqual(p.source,self.paths[0]);self.assertEqual(p.scene.currentData(),'image')
        p.match_photo_color();p.undo_photo_color();self.assertEqual(self.c.tint,before)
        self.assertFalse(self.settings.contains('auto_tint_before'))

    def test_drag_drop_prepares_without_apply(self):
        mime=QMimeData();mime.setUrls([QUrl.fromLocalFile(self.paths[0])])
        event=QDropEvent(QPointF(10,10),Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
        with patch.object(self.panel,'run_plasma') as apply:self.panel.dropEvent(event);apply.assert_not_called()
        self.assertTrue(event.isAccepted());self.assertEqual(self.panel.tabs.currentIndex(),1)
        self.assertEqual(self.panel.source,self.paths[0])

    def test_actual_qml_queue_pause_wrap_and_day_night(self):
        ui=Path('wallpaper/contents/ui').absolute()
        source=(ui/'main.qml').read_text().replace('import org.kde.plasma.plasmoid','').replace('WallpaperItem {','Item { property var configuration: testConfiguration',1)
        engine=QQmlEngine();config=QQmlPropertyMap()
        for k,v in dict(Scene='playlist',Source=build_playlist(self.paths,3),Speed=1.,Paused=False).items():config.insert(k,v)
        engine.rootContext().setContextProperty('testConfiguration',config)
        component=QQmlComponent(engine);component.setData(source.encode(),QUrl.fromLocalFile(str(ui/'QueueHost.qml')))
        obj=component.create();self.assertIsNotNone(obj,[e.toString() for e in component.errors()])
        self.assertEqual(obj.property('sceneMode'),'image')
        self.assertEqual(QUrl(obj.property('fileSource')).toLocalFile(),self.paths[0])
        QMetaObject.invokeMethod(obj,'advanceQueue');self.assertEqual(obj.property('queueIndex'),1)
        config.insert('Paused',True);QMetaObject.invokeMethod(obj,'advanceQueue');self.assertEqual(obj.property('queueIndex'),1)
        config.insert('Paused',False);QMetaObject.invokeMethod(obj,'advanceQueue');self.assertEqual(obj.property('queueIndex'),0)
        config.insert('Scene','daycycle')
        for hour in [0,5,6,17,18,21,22,23]:
            obj.setProperty('localHour',hour);self.assertEqual(obj.property('sceneMode'),day_scene(hour))
        config.insert('Scene','playlist');config.insert('Source','broken JSON')
        self.assertEqual(obj.property('sceneMode'),'aurora')
        obj.deleteLater();self.app.processEvents()

if __name__=='__main__':unittest.main()
