"""All 24 renderers, 4K surfaces, resource bounds and opt-in calendar flows."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QUICK_BACKEND']='software'
import hashlib,json,tempfile,unittest
from collections import Counter
from datetime import date
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QSettings
from PySide6.QtGui import QImage,QPainter
from PySide6.QtWidgets import QApplication
from holiday_catalog import SCENES,PACKS,QUALITY
from holiday_calendar import HolidayCalendar,orthodox_easter,builtin_scene,validate_event
from holiday_renderer import HolidayRenderer
from styles import capture,validate


class HolidayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.settings=QSettings(str(self.root/'settings.ini'),QSettings.Format.IniFormat)

    def tearDown(self):self.app.processEvents();self.temp.cleanup()

    def render(self,engine,width=640,height=360):
        image=QImage(width,height,QImage.Format.Format_ARGB32_Premultiplied);image.fill(0)
        p=QPainter(image);engine.draw(p,width,height);p.end();return image

    def controller(self):
        from main import Controller
        with patch('main.QSettings',return_value=self.settings):c=Controller(self.app)
        self.addCleanup(self.close,c);return c

    def close(self,c):
        c.autoplay.shutdown();c.timer.stop();c.calendar_timer.stop();c.tray.hide()
        for w in c.windows:w.close()
        if c.customization:c.customization.hide();c.customization.deleteLater()

    def test_24_distinct_scenes_eight_collections_and_animation(self):
        self.assertEqual(len(SCENES),24);self.assertEqual(len(PACKS),8)
        self.assertEqual(set(Counter(s.pack for s in SCENES.values()).values()),{3})
        hashes=set()
        blank=QImage(640,360,QImage.Format.Format_ARGB32_Premultiplied);blank.fill(0)
        for key in SCENES:
            engine=HolidayRenderer(key,'balanced',.8);engine.tick(.2)
            frame=self.render(engine);self.assertNotEqual(frame,blank,key)
            self.assertTrue(frame.hasAlphaChannel())
            hashes.add(hashlib.sha256(bytes(frame.constBits())).hexdigest())
            original=[(p['x'],p['y']) for p in engine.particles]
            engine.tick(.2);self.assertNotEqual(original,[(p['x'],p['y']) for p in engine.particles],key)
        self.assertEqual(len(hashes),24)

    def test_actual_4k_render_cache_and_quality_budgets(self):
        for key in ['holiday_fireworks','holiday_bats','holiday_pysanky']:
            engine=HolidayRenderer(key,'maximum',1,3);engine.reset(3840,2160)
            self.assertLessEqual(len(engine.particles),600)
            engine.tick(.2);a=self.render(engine,3840,2160);b=self.render(engine,3840,2160)
            self.assertEqual(a.size().width(),3840);self.assertEqual(a,b)
            self.assertLessEqual(len(engine.cache),192);self.assertLessEqual(engine.cache_bytes,16_000_000)
            # Most of the desktop remains transparent, rather than an opaque movie.
            self.assertGreater(sum(a.pixelColor(x,y).alpha()==0 for x in range(50,3800,200) for y in range(50,2100,200)),50)
        counts=[]
        for quality in QUALITY:
            engine=HolidayRenderer('holiday_snow_lights',quality);engine.reset(3840,2160);counts.append(len(engine.particles))
        self.assertEqual(counts,sorted(counts));self.assertEqual(len(set(counts)),3)

    def test_calendar_defaults_movable_easter_personal_priority_and_leap_day(self):
        calendar=HolidayCalendar(self.settings);self.assertFalse(calendar.enabled)
        self.assertIsNone(calendar.scene_for(date(2026,12,25)))
        calendar.set_enabled(True)
        self.assertEqual(calendar.scene_for(date(2026,12,25)),'holiday_christmas_stars')
        self.assertEqual(calendar.scene_for(date(2027,1,1)),'holiday_snow_lights')
        self.assertEqual(orthodox_easter(2025),date(2025,4,20));self.assertEqual(orthodox_easter(2026),date(2026,4,12));self.assertEqual(orthodox_easter(2027),date(2027,5,2))
        self.assertEqual(builtin_scene(date(2026,4,12)),'holiday_pysanky')
        for year in range(2000,2101):self.assertEqual(orthodox_easter(year).weekday(),6)
        first=calendar.add(dict(title='Birthday',month=12,day=25,scene='holiday_birthday_wish',message='Зі святом, Олено!'))
        self.assertEqual(calendar.scene_for(date(2026,12,25)),'holiday_birthday_wish')
        self.assertEqual(calendar.message_for(date(2026,12,25)),'Зі святом, Олено!')
        second=calendar.add(dict(title='Another',month=12,day=25,scene='holiday_balloons'))
        self.assertEqual(calendar.scene_for(date(2026,12,25)),'holiday_balloons')
        calendar.remove(second['id']);self.assertEqual(calendar.scene_for(date(2026,12,25)),first['scene'])
        calendar.add(dict(title='Leap',month=2,day=29,scene='holiday_sakura_garden'))
        self.assertIsNone(calendar.personal(date(2027,2,28)));self.assertIsNotNone(calendar.personal(date(2028,2,29)))
        self.assertEqual(HolidayCalendar(self.settings).events,calendar.events)
        with self.assertRaises(ValueError):validate_event(dict(title='bad',month=2,day=30,scene='holiday_balloons'))
        with self.assertRaises(ValueError):validate_event(dict(title='bad',month=True,day=2,scene='holiday_balloons'))

    def test_invalid_saved_settings_fall_back_and_events_limit(self):
        self.settings.setValue('holidays/intensity','nan');self.settings.setValue('holidays/quality','bad')
        self.settings.setValue('holidays/events','[{"month":99}]')
        c=HolidayCalendar(self.settings);self.assertEqual(c.quality,'balanced');self.assertEqual(c.events,[]);self.assertEqual(c.intensity,.8)
        for i in range(50):c.add(dict(title=str(i),month=1,day=1,scene='holiday_fireworks'))
        with self.assertRaises(ValueError):c.add(dict(title='51',month=1,day=1,scene='holiday_fireworks'))

    def test_scene_selection_preview_apply_undo_and_quality_does_not_rewrite_fps(self):
        c=self.controller();c.open_customization();p=c.customization
        self.assertFalse(p._lazy_areas['holiday_page'].ready)
        before=capture(c);p.open_section(15);page=p.holiday_page
        page.pack.setCurrentIndex(page.pack.findData('halloween'));page.scenes.setCurrentRow(1)
        self.assertEqual(capture(c),before)
        page.use_scene();self.assertEqual(c.mode,'holiday_pumpkins');self.assertTrue(c.effects_enabled)
        self.assertIsNotNone(c.windows[0].holiday_engine)
        validate(capture(c))
        c.set_fps(60);page.quality.setCurrentIndex(page.quality.findData('light'));c.tick()
        self.assertEqual(c.fps,60);self.assertEqual(c.timer.interval(),50)
        c.widgets.configure('style','dotline');self.settings.setValue('wallpaper_scene','ocean')
        page.undo();self.assertEqual(c.mode,before['mode']);self.assertEqual(c.widgets.style,'dotline');self.assertEqual(self.settings.value('wallpaper_scene'),'ocean')
        p.go_home();self.assertFalse(page.preview.timer.isActive())

    def test_automatic_calendar_and_per_monitor_scene_use_current_message(self):
        c=self.controller();c.holidays.set_enabled(True)
        c.holidays.add(dict(title='Birthday',month=10,day=31,scene='holiday_birthday_wish',message='Привіт, друже!'))
        with patch('main.date') as clock:
            clock.today.return_value=date(2026,10,31)
            c.set_mode('auto');self.assertEqual(c.current,'holiday_birthday_wish');self.assertEqual(c.holiday_message(),'Привіт, друже!')
            c.set_mode('rain');self.assertEqual(c.current,'rain');c.check_calendar();self.assertEqual(c.mode,'rain')
            screen=c.windows[0].screen;c.monitors.set(screen.name() or 'test','auto',True)
            if screen.name():self.assertEqual(c.holiday_message(screen),'Привіт, друже!')
            c.set_mode('auto');clock.today.return_value=date(2026,11,1);c.check_calendar();self.assertEqual(c.current,'autumn')

    def test_calendar_ui_add_apply_return_and_remove(self):
        c=self.controller();c.open_customization();p=c.customization;p.open_section(15);page=p.holiday_page
        today=date.today();before=capture(c)
        page.event_name.setText('Моє свято');page.day.setValue(today.day);page.month.setValue(today.month)
        page.event_scene.setCurrentIndex(page.event_scene.findData('holiday_birthday_wish'));page.event_message.setText('Чудового дня!')
        page.add_event();self.assertEqual(len(c.holidays.events),1);self.assertEqual(capture(c),before)
        page.calendar.setChecked(True)
        self.assertEqual(c.mode,'auto');self.assertEqual(c.current,'holiday_birthday_wish')
        self.assertEqual(c.windows[0].holiday_engine.greeting,'Чудового дня!')
        page.pack.setCurrentIndex(page.pack.findData('halloween'));page.use_scene();self.assertNotEqual(c.mode,'auto')
        page.use_calendar();self.assertEqual(c.mode,'auto');self.assertEqual(c.current,'holiday_birthday_wish')
        page.undo();self.assertFalse(c.holidays.enabled);self.assertEqual(c.mode,before['mode'])
        page.events.setCurrentRow(0);page.remove_event();self.assertEqual(c.holidays.events,[])

    def test_all_24_integrate_with_overlay_and_pause_without_advancing(self):
        c=self.controller();w=c.windows[0]
        for key in SCENES:
            c.set_mode(key);w.tick(.1)
            self.assertEqual(w.holiday_engine.scene.id,key)
            self.assertFalse(w.grab().isNull())
        elapsed=w.holiday_engine.time;c.pause(True);c.tick();self.assertEqual(w.holiday_engine.time,elapsed)
        c.pause(False);c.effects_enabled=False;c.tick();self.assertEqual(w.holiday_engine.time,elapsed)

if __name__=='__main__':unittest.main()
