import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import ctypes,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QRect,QSettings
from PySide6.QtGui import QWindow
from PySide6.QtWidgets import QApplication
import shiboken6
from overlay_backend import choose_backend,frame_budget,build_bridge,NativeLayer

class HyprlandBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_selection_and_hidpi_budget_do_not_rewrite_user_fps(self):
        self.assertEqual(choose_backend([] ,{'XDG_CURRENT_DESKTOP':'NothingShell:Hyprland','WAYLAND_DISPLAY':'wayland-1'}),'hyprland')
        self.assertEqual(choose_backend(['--compat-overlay'],{'HYPRLAND_INSTANCE_SIGNATURE':'host'}),'compat')
        self.assertEqual(choose_backend([],{'XDG_CURRENT_DESKTOP':'KDE'}),'compat')
        with self.assertRaises(ValueError):choose_backend(['--hyprland','--compat-overlay'],{})
        self.assertEqual(frame_budget(60,'hyprland',QRect(0,0,1920,1080),2),24)
        self.assertEqual(frame_budget(60,'hyprland',QRect(0,0,1920,1080)),30)
        self.assertEqual(frame_budget(20,'hyprland',QRect(0,0,1920,1080)),20)
        self.assertEqual(frame_budget(60,'compat',QRect(0,0,3840,2160)),60)
    def test_compiled_layer_interface_never_requests_keyboard_or_reserved_space(self):
        import shutil
        if not shutil.which('c++') or not Path('/usr/include/LayerShellQt/Window').exists():self.skipTest('Qt/LayerShellQt development dependencies unavailable')
        with tempfile.TemporaryDirectory() as directory:
            library=build_bridge(directory);backend=NativeLayer(library)
            window=QWindow();backend.attach(window,self.app.primaryScreen())
            read=backend.library.seasonal_layer_property
            read.argtypes=[ctypes.c_void_p,ctypes.c_int];read.restype=ctypes.c_int
            pointer=shiboken6.getCppPointer(window)[0]
            self.assertEqual([read(pointer,key) for key in range(4)],[0,-1,2,15])
            # Only this opted-in window has the layer role; no global Qt shell override.
            self.assertNotEqual(os.environ.get('QT_WAYLAND_SHELL_INTEGRATION'),'layer-shell')
            self.assertEqual(build_bridge(directory),library)
    def test_hyprland_fullscreen_poll_avoids_kwin_and_wallpaper_calls(self):
        from auto_playback import AutoPlayback
        with tempfile.TemporaryDirectory() as d:
            settings=QSettings(str(Path(d)/'settings.ini'),QSettings.Format.IniFormat)
            with patch('auto_playback.is_hyprland',return_value=True):auto=AutoPlayback(settings)
            auto.game_enabled=True
            with patch('auto_playback.shutil.which',return_value='/usr/bin/hyprctl'),patch.object(auto.commands,'push') as push,patch.object(auto.commands,'start') as start,patch.object(auto.wallpaper,'push') as wallpaper:
                auto.start_game();self.assertEqual(push.call_args.args[0],['/usr/bin/hyprctl','-j','activewindow'])
                receive=push.call_args.args[1];receive(json.dumps({'fullscreen':2}));self.assertTrue(auto.fullscreen)
                receive('{}');self.assertFalse(auto.fullscreen)
                with self.assertRaises(ValueError):receive('[]')
                auto.sync_wallpaper();wallpaper.assert_not_called()
            auto.shutdown()

    def test_mode_selector_persists_only_for_next_launch(self):
        from types import SimpleNamespace
        from PySide6.QtWidgets import QComboBox
        from preferences import PreferencesPage
        with tempfile.TemporaryDirectory() as directory:
            settings=QSettings(str(Path(directory)/'settings.ini'),QSettings.Format.IniFormat)
            settings.setValue('fps',45);messages=[]
            page=PreferencesPage(SimpleNamespace(c=SimpleNamespace(settings=settings),note=messages.append))
            choice=page.findChild(QComboBox,'overlay-backend-choice')
            self.assertIsNone(settings.value('overlay_backend'))
            choice.setCurrentIndex(choice.findData('hyprland'))
            self.assertEqual(settings.value('overlay_backend'),'hyprland')
            self.assertEqual(settings.value('fps',type=int),45)
            self.assertTrue(messages)
            page.close();page.deleteLater()

    def test_corrupt_cache_is_rebuilt_before_loading(self):
        import hashlib,shutil
        if not shutil.which('c++') or not Path('/usr/include/LayerShellQt/Window').exists():self.skipTest('Qt/LayerShellQt development dependencies unavailable')
        with tempfile.TemporaryDirectory() as directory:
            library=build_bridge(directory)
            damaged=library.with_name('damaged.so');damaged.write_bytes(b'not a shared library');damaged.replace(library)
            rebuilt=build_bridge(directory)
            self.assertEqual(rebuilt,library)
            self.assertGreater(rebuilt.stat().st_size,100)
            record=json.loads((rebuilt.parent/'bridge.json').read_text())
            self.assertEqual(record['sha256'],hashlib.sha256(rebuilt.read_bytes()).hexdigest())
    def test_diagnostic_is_read_only_and_does_not_echo_environment(self):
        from hyprland_check import collect
        with patch('hyprland_check.socket.socket',side_effect=PermissionError('blocked')),patch('hyprland_check.shutil.which',return_value=None),patch('hyprland_check.ctypes.util.find_library',return_value=None),patch('hyprland_check.subprocess.run') as run:
            report=collect({'XDG_CURRENT_DESKTOP':'Hyprland','WAYLAND_DISPLAY':'wayland-0','SECRET':'never-include-this'})
            self.assertFalse(report['readyToTry']);run.assert_not_called()
            self.assertNotIn('never-include-this',json.dumps(report))
            self.assertTrue(any(row['name']=='Wayland' and row['status']=='blocked' for row in report['checks']))
    def test_preferences_runs_diagnostic_on_demand_and_finishes(self):
        from types import SimpleNamespace
        from PySide6.QtCore import QEventLoop,QTimer
        from preferences import PreferencesPage
        with tempfile.TemporaryDirectory() as directory:
            settings=QSettings(str(Path(directory)/'settings.ini'),QSettings.Format.IniFormat)
            page=PreferencesPage(SimpleNamespace(c=SimpleNamespace(settings=settings,overlay_backend='compat'),note=lambda _:None))
            self.assertFalse(page.check_timeout.isActive())
            self.assertIn('сумісності',page.active_backend.text())
            loop=QEventLoop();page.check_process.finished.connect(loop.quit)
            guard=QTimer();guard.setSingleShot(True);guard.setInterval(10000);guard.timeout.connect(loop.quit)
            page.check_hyprland();guard.start();loop.exec();guard.stop()
            self.assertTrue(page.check_button.isEnabled())
            self.assertIn('Wayland',page.check_output.toPlainText())
            self.assertFalse(page.check_timeout.isActive())
            page.stop_check();page.close();page.deleteLater()
