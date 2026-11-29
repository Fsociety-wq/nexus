"""Generator reproducibility, transient cursor data and integration without apply."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QUICK_BACKEND']='software'
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QSettings,QPointF,QRect
from PySide6.QtGui import QImage,QPainter,QColor
from PySide6.QtWidgets import QApplication
from screen_accents import ScreenAccents
from wallpaper_maker import render,save,key,PALETTES,validate
from particle_effects import advance,paint
from styles import capture


class WorkshopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_generator_deterministic_varied_validated_and_png(self):
        with tempfile.TemporaryDirectory() as directory:
            for pattern in ['gradient','dots','orbits']:
                recipe={'pattern':pattern,'colors':PALETTES['М’ята'],'seed':12}
                a=render(recipe);b=render(recipe)
                self.assertEqual(a,b)
                changed=dict(recipe,seed=41);self.assertNotEqual(a,render(changed))
                self.assertEqual(a.size().width(),640)
                self.assertNotEqual(key(recipe,(1920,1080)),key(changed,(1920,1080)))
                target=Path(directory)/(pattern+'.png');save(a,target)
                self.assertEqual(QImage(str(target)).size(),a.size())
            with self.assertRaises(ValueError):render({'pattern':'unknown','colors':[]})
            with self.assertRaises(ValueError):render(recipe,40000,40000)
            with self.assertRaises(ValueError):validate(dict(recipe,colors=['red','bad','blue']))

    def test_cursor_is_bounded_fades_maps_negative_monitor_and_pauses(self):
        with tempfile.TemporaryDirectory() as directory:
            settings=QSettings(str(Path(directory)/'settings.ini'),QSettings.Format.IniFormat)
            cursor=ScreenAccents(settings);cursor.configure('mode','comet')
            for i in range(100):cursor.update(i/100,QPointF(-190+i,50))
            self.assertLessEqual(len(cursor.points),36)
            image=QImage(200,200,QImage.Format.Format_ARGB32_Premultiplied);image.fill(0)
            painter=QPainter(image);cursor.draw(painter,QRect(-200,0,200,200),1);painter.end()
            self.assertTrue(any(image.pixelColor(x,50).alpha()>0 for x in range(20,110)))
            cursor.update(3,QPointF(-91,50));self.assertEqual(len(cursor.points),0)
            cursor.configure('mode','halo');cursor.update(4,QPointF(-100,100))
            image.fill(0);painter=QPainter(image);cursor.draw(painter,QRect(-200,0,200,200),4);painter.end()
            self.assertGreater(image.pixelColor(100,100).alpha(),0)
            self.assertFalse(any('point' in k or 'position' in k for k in settings.allKeys()))
            cursor.configure('mode','off');self.assertFalse(cursor.points);self.assertIsNone(cursor.position)
            self.assertEqual(ScreenAccents(settings).mode,'off')

    def test_each_new_particle_moves_and_draws(self):
        for mode in ['butterflies','lanterns','diamonds','bokeh']:
            p=dict(x=100.,y=100.,phase=1.,angle=0.,spin=2.,speed=30.,size=9.,tint=.4)
            before=(p['x'],p['y']);self.assertTrue(advance(p,mode,.1,200,200));self.assertNotEqual(before,(p['x'],p['y']))
            image=QImage(100,100,QImage.Format.Format_ARGB32_Premultiplied);image.fill(0)
            painter=QPainter(image);painter.translate(50,50)
            self.assertTrue(paint(painter,p,mode,QColor));painter.end()
            self.assertTrue(any(image.pixelColor(x,y).alpha()>0 for x in range(25,76) for y in range(25,76)))

    def test_workshop_stages_generated_wallpaper_without_applying_and_cursor_persists(self):
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);settings=QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat)
            with patch('main.QSettings',return_value=settings):c=Controller(self.app)
            c.open_customization();panel=c.customization
            self.assertFalse(panel._lazy_areas['workshop_page'].ready)
            before=capture(c);panel.open_section(13);page=panel.workshop_page
            self.assertEqual(capture(c),before)
            page.palette.setCurrentText('Dotline');page.pattern.setCurrentIndex(1)
            self.assertEqual(capture(c),before)
            with patch('workshop_page.QStandardPaths.writableLocation',return_value=str(root/'data')),patch.object(panel,'run_plasma') as apply:
                page.stage_image();apply.assert_not_called()
            self.assertEqual(panel.tabs.currentIndex(),1)
            self.assertTrue(Path(panel.source).is_file());self.assertEqual(panel.scene.currentData(),'image')
            self.assertEqual(capture(c),before)
            page.cursor_mode.setCurrentIndex(2);self.assertEqual(c.accents.mode,'comet')
            c.effects_enabled=False;c.tick();self.assertEqual(c.timer.interval(),round(1000/c.fps))
            c.pause(True);self.assertIsNone(c.accents.position)
            c.timer.stop();c.calendar_timer.stop();c.tray.hide()
            for window in c.windows:window.close()
            panel.hide();panel.deleteLater();self.app.processEvents()

if __name__=='__main__':unittest.main()
