"""Accent changes and restoration in an isolated KDE config."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QColor
from dotline_accents import ACCENTS,accent_changes
from test_appearance import AppearanceTests as Helpers

class AccentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    wait=Helpers.wait
    backend=Helpers.backend

    def test_presets_roundtrip_and_keep_other_settings(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'XDG_CONFIG_HOME':directory}):
            root=Path(directory);config=root/'kdeglobals'
            config.write_text('[General]\nColorScheme=MyTheme\n[Colors:Window]\nForegroundLink=11,22,33\nBackgroundNormal=15,15,15\n[Icons]\nTheme=mine\n')
            b=self.backend(root)
            # Test writer must not emit any notification to the live session.
            writer=root/'writer';import shutil
            real=shutil.which('kwriteconfig6')
            writer.write_text('#!/usr/bin/python3\nimport os,sys\nos.execv('+repr(real)+',['+repr(real)+']+[a for a in sys.argv[1:] if a!="--notify"])\n');writer.chmod(0o755);b.writer=str(writer)
            for preset in ('mint','lavender','mono'):
                ok,msg=self.wait(lambda cb:b.apply_settings('dotline_accent',accent_changes(preset),cb));self.assertTrue(ok,msg)
            backup=b.read_backup('dotline_accent')
            old={tuple(row[:3]):row[3] for row in backup['keys']}
            self.assertEqual(old[('kdeglobals','Colors:Window','ForegroundLink')],'11,22,33')
            text=config.read_text();self.assertIn('ForegroundLink=239,239,239',text)
            self.assertIn('BackgroundNormal=15,15,15',text);self.assertIn('Theme=mine',text);self.assertIn('ColorScheme=MyTheme',text)
            self.assertTrue(self.wait(lambda cb:b.restore('dotline_accent',cb))[0])
            text=config.read_text();self.assertIn('ForegroundLink=11,22,33',text);self.assertNotIn('AccentColor=',text)
            self.assertFalse(b.backup_file('dotline_accent').exists())

    def test_preview_does_not_apply_and_buttons_use_selected_accent(self):
        from PySide6.QtCore import QSettings
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            settings=QSettings(directory+'/app.ini',QSettings.Format.IniFormat)
            with patch('main.QSettings',return_value=settings):c=Controller(self.app)
            c.open_customization();panel=c.customization;page=panel.dotline_page
            with patch.object(c.appearance,'apply_settings') as native:
                for i in range(page.accent_choice.count()):page.accent_choice.setCurrentIndex(i)
                native.assert_not_called()
                self.assertIn('#efefef',page.accent_preview.styleSheet())
                def apply(feature,changes,callback):
                    self.assertEqual(feature,'dotline_accent');self.assertEqual(changes,accent_changes('mono'));callback(True,'done')
                native.side_effect=apply;page.apply_accent()
                self.assertEqual(settings.value('dotline/accent'),'mono');self.assertTrue(page.accent_use.isEnabled())
            c.timer.stop();c.calendar_timer.stop();c.tray.hide()
            for w in c.windows:w.close()
            panel.hide();panel.deleteLater()

    def test_all_presets_readable_and_unknown_rejected(self):
        def luminance(c):
            vals=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in (c.redF(),c.greenF(),c.blueF())]
            return sum(a*b for a,b in zip(vals,(.2126,.7152,.0722)))
        dark=luminance(QColor('#161616'))
        for name,(_,hexcolor) in ACCENTS.items():
            self.assertGreater((luminance(QColor(hexcolor))+.05)/(dark+.05),4.5,name)
            self.assertEqual(accent_changes(name)[('kdeglobals','Colors:Selection','ForegroundNormal')],'22,22,22')
        with self.assertRaises(ValueError):accent_changes('unknown')

del Helpers
