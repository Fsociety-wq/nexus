"""Lazy initialization, idle work, thumbnail bounds and image wallpaper import."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['QT_QUICK_BACKEND']='software'
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QSettings,QUrl
from PySide6.QtGui import QImage,QColor
from PySide6.QtWidgets import QApplication
from catalog_preview import ScreenshotStore
from wallpaper_files import wallpaper_kind
from styles import capture,validate


class LightStudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        from main import Controller
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        settings=QSettings(str(self.root/'settings.ini'),QSettings.Format.IniFormat)
        with patch('main.QSettings',return_value=settings):self.c=Controller(self.app)
        self.c.open_customization();self.panel=self.c.customization

    def tearDown(self):
        self.c.timer.stop();self.c.calendar_timer.stop();self.c.tray.hide()
        for window in self.c.windows:window.close()
        self.panel.installer_page.poller.stop();self.panel.hide();self.panel.deleteLater()
        self.app.processEvents();self.temp.cleanup()

    def test_initial_screen_has_five_sections_no_qml_or_asset_scan(self):
        p=self.panel
        self.assertEqual([i for i in range(p.navigation.count()) if not p.navigation.item(i).isHidden()],[0,1,8,9,11])
        self.assertIsNone(p.preview);self.assertIsNone(p.styles_page.preview)
        self.assertFalse(any(area.ready for area in p._lazy_areas.values()))
        self.assertTrue(p.styles_page.advanced.isHidden())
        p.nav_search.setText('анімації')
        self.assertFalse(p.navigation.item(10).isHidden())
        p.nav_search.clear();self.assertTrue(p.navigation.item(10).isHidden())
        p.navigation.setCurrentRow(9)
        self.assertTrue(p._lazy_areas['typography_page'].ready)
        page=p.typography_page
        p.navigation.setCurrentRow(0);p.navigation.setCurrentRow(9)
        self.assertIs(page,p.typography_page)

    def test_preview_runs_only_after_request_and_pauses_on_exit(self):
        self.panel.open_section(0)
        page=self.panel.styles_page
        page.more.setChecked(True);page.preview_toggle.setChecked(True)
        self.assertIsNotNone(page.preview)
        self.assertFalse(page.preview.rootObject().property('paused'))
        self.panel.navigation.setCurrentRow(11)
        self.assertTrue(page.preview.rootObject().property('paused'))
        self.panel.navigation.setCurrentRow(0);page.more.setChecked(False)
        self.assertTrue(page.preview.rootObject().property('paused'))
        self.panel.navigation.setCurrentRow(1)
        self.assertIsNotNone(self.panel.preview)
        self.panel.navigation.setCurrentRow(0)
        self.assertTrue(self.panel.preview.rootObject().property('paused'))

    def test_home_three_actions_back_and_icons_are_read_only(self):
        p=self.panel
        before=capture(self.c)
        self.assertIs(p.shell.currentWidget(),p.home_page)
        self.assertTrue(p.sidebar.isHidden())
        self.assertEqual(len(p.home_page.actions),3)
        self.assertFalse(any(area.ready for area in p._lazy_areas.values()))
        for button,index in zip(p.home_page.actions,[0,1,9]):
            button.click()
            self.assertIs(p.shell.currentWidget(),p.workspace)
            self.assertEqual(p.tabs.currentIndex(),index)
            self.assertTrue(p.back_button.isVisible())
            if index==9:
                self.assertEqual(p.typography_page.asset_tabs.currentIndex(),1)
                self.assertTrue(p.typography_page.asset_tabs.tabBar().isHidden())
                self.assertTrue(p.typography_page.icon_extras.isHidden())
            p.back_button.click()
            self.assertIs(p.shell.currentWidget(),p.home_page)
            self.assertTrue(p.back_button.isHidden())
        self.assertEqual(capture(self.c),before)
        p.open_fonts()
        self.assertEqual(p.typography_page.asset_tabs.currentIndex(),0)

    def test_idle_timer_and_disabled_particles_do_no_animation_work(self):
        self.c.effects_enabled=False
        before=[dict(p) for p in self.c.windows[0].particles]
        self.c.tick();self.assertEqual(self.c.timer.interval(),1000)
        self.assertEqual(self.c.windows[0].particles,before)
        self.c.effects_enabled=True;self.c.tick()
        self.assertEqual(self.c.timer.interval(),round(1000/self.c.fps))
        self.c.pause(True);self.assertEqual(self.c.timer.interval(),1000)
        self.c.pause(False);self.assertEqual(self.c.timer.interval(),round(1000/self.c.fps))

    def test_photo_validation_preview_and_plasma_apply(self):
        image=QImage(800,450,QImage.Format.Format_RGB32);image.fill(QColor('#47888a'))
        path=self.root/'landscape.png';image.save(str(path))
        self.assertEqual(wallpaper_kind(path),'image')
        p=self.panel
        with patch('customize.QFileDialog.getOpenFileName',return_value=(str(path),'Images')):
            p.choose_wallpaper()
        self.assertEqual(p.scene.currentData(),'image')
        self.assertFalse(p.file_preview.pixmap().isNull())
        data=capture(self.c);data['wallpaper']['scene']='image';data['wallpaper']['source']=str(path)
        validate(data)
        with patch('customize.shutil.copytree'),patch.object(p,'run_plasma') as apply:
            p.apply_wallpaper()
            self.assertIn(QUrl.fromLocalFile(str(path)).toString(),apply.call_args.args[0])
            self.assertIn('image',apply.call_args.args[0])
        bad=self.root/'bad.png';bad.write_text('not an image')
        with self.assertRaises(ValueError):wallpaper_kind(bad)
        missing=self.root/'missing.mp4'
        with self.assertRaises(ValueError):wallpaper_kind(missing)

    def test_thumbnail_cache_decodes_small_and_reuses_until_file_changes(self):
        image=QImage(2200,1400,QImage.Format.Format_RGB32);image.fill(QColor('red'))
        path=self.root/'photo.png';image.save(str(path))
        store=ScreenshotStore(cache_root=self.root/'cache')
        shot={'url':'https://example.invalid/photo.png'}
        with patch.object(store,'local_path',return_value=path):
            first=store.thumbnail(shot);second=store.thumbnail(shot)
            self.assertLessEqual(first.width(),190);self.assertLessEqual(first.height(),105)
            self.assertEqual(first.cacheKey(),second.cacheKey())
            self.assertEqual(len(store.memory),0)
            image.fill(QColor('blue'));image.save(str(path))
            third=store.thumbnail(shot)
            self.assertNotEqual(first.cacheKey(),third.cacheKey())
            self.assertGreater(third.toImage().pixelColor(15,15).blue(),200)

if __name__=='__main__':unittest.main()
