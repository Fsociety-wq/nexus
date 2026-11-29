"""Isolated native assets, palette restore, wallpaper script and Dotline flow."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QUICK_BACKEND']='software'
import json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
from PySide6.QtCore import QSettings,QEventLoop,QTimer
from PySide6.QtGui import QImage,QPainter
from PySide6.QtWidgets import QApplication
from dotline_theme import ASSETS,PACKAGE,install,palette_keys,wallpaper_path
from dotline_page import wallpaper_change
from kde_appearance import KDEAppearance
from styles import capture


class DotlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def wait(self,launch):
        loop=QEventLoop();result=[]
        def done(*args):result.extend(args);loop.quit()
        launch(done)
        if not result:
            timer=QTimer();timer.setSingleShot(True);timer.timeout.connect(loop.quit);timer.start(20000);loop.exec();timer.stop()
        self.assertTrue(result,'Operation timed out');return result

    def test_asset_install_idempotent_update_and_transaction_rollback(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);unrelated=root/'other';unrelated.write_text('Keep')
            install(root);install(root)
            self.assertFalse((root/'seasonal-overlay/dotline-asset-backups').exists())
            colors=root/'color-schemes/SeasonalDotline.colors';colors.write_text('my old custom version')
            metadata=root/'plasma/look-and-feel'/PACKAGE/'metadata.json';metadata.write_text('custom metadata')
            with patch('dotline_theme.shutil.copytree',side_effect=OSError('simulated copy failure')):
                with self.assertRaises(OSError):install(root)
            self.assertEqual(colors.read_text(),'my old custom version');self.assertEqual(metadata.read_text(),'custom metadata')
            self.assertFalse(list(root.rglob('.dotline-*')))
            install(root)
            self.assertTrue(list((root/'seasonal-overlay/dotline-asset-backups').rglob('SeasonalDotline.colors')))
            self.assertEqual(unrelated.read_text(),'Keep')
            self.assertTrue(wallpaper_path(root).is_file())

    def test_symlink_conflict_is_rejected_before_other_components_change(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);outside=root/'outside';outside.mkdir();(root/'icons').symlink_to(outside)
            with self.assertRaises(ValueError):install(root)
            self.assertFalse((root/'color-schemes').exists());self.assertEqual(list(outside.iterdir()),[])

    def test_native_kpackage_validation_in_temporary_directory(self):
        executable=shutil.which('kpackagetool6')
        if not executable:self.skipTest('KPackage tools unavailable')
        with tempfile.TemporaryDirectory() as directory:
            for type_name,source,subdir in [('Plasma/LookAndFeel',ASSETS/'plasma/look-and-feel'/PACKAGE,'global'),('Plasma/Theme',ASSETS/'plasma/desktoptheme/seasonal-dotline','plasma'),('Wallpaper/Images',ASSETS/'wallpapers'/PACKAGE,'wallpapers')]:
                target=Path(directory)/subdir
                result=subprocess.run([executable,'--type',type_name,'--packageroot',str(target),'--install',str(source)],capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_native_palette_capture_reapply_restore_without_touching_live_session(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'XDG_CONFIG_HOME':directory}):
            root=Path(directory);config=root/'kdeglobals'
            config.write_text('[General]\nColorScheme=MyCustom\n[Colors:Window]\nBackgroundNormal=11,22,33\n[Icons]\nTheme=breeze\n[Other]\nKeep=untouched\n')
            writer=root/'write';real_writer=shutil.which('kwriteconfig6')
            writer.write_text('#!/usr/bin/python3\nimport os,sys\nos.execv('+repr(real_writer)+', ['+repr(real_writer)+']+[arg for arg in sys.argv[1:] if arg!="--notify"])\n');writer.chmod(0o755)
            tool=root/'apply'
            tool.write_text('''#!/usr/bin/python3
import os,configparser
from pathlib import Path
path=Path(os.environ['XDG_CONFIG_HOME'])/'kdeglobals'
c=configparser.ConfigParser();c.optionxform=str;c.read(path)
if not c.has_section('KDE'):c.add_section('KDE')
c['KDE']['LookAndFeelPackage']='local.seasonal.dotline'
c['General']['ColorScheme']='SeasonalDotline';c['Colors:Window']['BackgroundNormal']='22,22,22';c['Icons']['Theme']='seasonal-dotline'
with path.open('w') as f:c.write(f,space_around_delimiters=False)
''');tool.chmod(0o755)
            backend=KDEAppearance(state_root=root/'backups');backend.qdbus='/usr/bin/true';backend.writer=str(writer);backend.notify=lambda _:None
            real_which=shutil.which
            with patch('kde_appearance.shutil.which',side_effect=lambda name:str(tool) if name=='plasma-apply-lookandfeel' else real_which(name)):
                for _ in range(2):
                    okay,msg=self.wait(lambda cb:backend.apply_theme(PACKAGE,{PACKAGE:True},cb,feature='dotline'))
                    self.assertTrue(okay,msg)
            backup=backend.read_backup('dotline')
            old={tuple(row[:3]):row[3] for row in backup['keys']}
            self.assertEqual(old[('kdeglobals','Colors:Window','BackgroundNormal')],'11,22,33')
            self.assertGreater(len(palette_keys()),90)
            okay,msg=self.wait(lambda cb:backend.restore('dotline',cb));self.assertTrue(okay,msg)
            self.assertIn('BackgroundNormal=11,22,33',config.read_text());self.assertIn('ColorScheme=MyCustom',config.read_text())
            self.assertIn('Theme=breeze',config.read_text());self.assertIn('Keep=untouched',config.read_text())
            self.assertFalse(backend.backup_file('dotline').exists())

    def test_wallpaper_restore_keeps_each_desktop_original_and_previous_live_settings(self):
        payload={'apply':wallpaper_change('file:///tmp/dotline.png'),'restore':wallpaper_change(restore=True)}
        program='''const assert=require('assert');
const scripts=JSON.parse(process.argv[1]);
const plugin='local.seasonal.studio';
function desktop(type){return {wallpaperPlugin:type,currentConfigGroup:[],store:{},readConfig(k,d){return this.store[JSON.stringify(this.currentConfigGroup)+k]??d},writeConfig(k,v){this.store[JSON.stringify(this.currentConfigGroup)+k]=v}}}
const a=desktop('org.kde.image'),b=desktop(plugin);let desks=[a,b];
b.currentConfigGroup=['Wallpaper',plugin,'General'];b.writeConfig('Scene','video');b.writeConfig('Source','file:///old.mp4');b.writeConfig('Paused',true);
function currentActivity(){return 'active'}function desktopsForActivity(){return desks}function print(){}
eval(scripts.apply);eval(scripts.apply);
assert.equal(a.wallpaperPlugin,plugin);assert.equal(b.wallpaperPlugin,plugin);
eval(scripts.restore);
assert.equal(a.wallpaperPlugin,'org.kde.image');assert.equal(b.wallpaperPlugin,plugin);
b.currentConfigGroup=['Wallpaper',plugin,'General'];assert.equal(b.readConfig('Scene',''),'video');assert.equal(b.readConfig('Source',''),'file:///old.mp4');assert.equal(b.readConfig('Paused',false),true);
'''
        result=subprocess.run(['node','-e',program,json.dumps(payload)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_style_entry_opens_theme_and_optional_extras_are_reversible(self):
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);settings=QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat)
            with patch('main.QSettings',return_value=settings),patch('main.KDEAppearance',return_value=KDEAppearance(state_root=root/'appearance-backups')):controller=Controller(self.app)
            controller.open_customization();panel=controller.customization
            panel.styles_page.choose_card('Dotline');panel.styles_page.use_style()
            self.assertEqual(panel.tabs.currentIndex(),12)
            page=panel.dotline_page
            self.assertFalse(page.extras.isChecked())
            data=install(root/'data');before=capture(controller)
            settings.setValue('wallpaper_paused',True);panel.wall_paused=True
            page.extras.setChecked(True)
            def fake_apply(package,installed,cb,feature):
                self.assertEqual(package,PACKAGE);self.assertEqual(feature,'dotline');cb(True,'done')
            def fake_plasma(script,message,callback):callback()
            with patch('dotline_page.install',return_value=data),patch.object(controller.appearance,'apply_theme',side_effect=fake_apply),patch.object(panel,'run_plasma',side_effect=fake_plasma):page.apply_theme()
            self.assertEqual(controller.widgets.style,'dotline')
            image=QImage(1280,720,QImage.Format.Format_ARGB32_Premultiplied);image.fill(0)
            painter=QPainter(image);controller.widgets.draw(painter,1280,720,datetime(2026,11,29,12,48));painter.end()
            self.assertFalse(image.isNull())
            with patch.object(panel,'run_plasma',side_effect=fake_plasma):page.restore()
            self.assertEqual(capture(controller),before);self.assertTrue(panel.wall_paused)
            controller.timer.stop();controller.calendar_timer.stop();controller.tray.hide()
            for window in controller.windows:window.close()
            panel.hide();panel.deleteLater()

if __name__=='__main__':unittest.main()
