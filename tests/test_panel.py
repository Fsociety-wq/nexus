"""Real QML layout and preference regression coverage."""
import json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nothing import config
from test_foundation import LaunchTests
fixture=LaunchTests.fixture
del LaunchTests

class PanelTests(unittest.TestCase):
    def test_old_v1_settings_gain_panel_defaults_without_rewriting(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text('{"version":1,"theme":"light"}')
            before=path.read_bytes();data=config.read(path)
            self.assertTrue(data['showPinnedApps']);self.assertTrue(data['showDesktopClock']);self.assertEqual(data['clockFormat'],'24h')
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(config.change('clockFormat','12h',path)['theme'],'light')
            for key,value in [('showPinnedApps','yes'),('showDesktopClock',1),('showPanelDate',None),('clockFormat','anything')]:
                with self.subTest(key=key),self.assertRaises(config.ConfigError):config.change(key,value,path)
    def test_real_qml_panel_fits_and_keeps_active_workspace(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,marker=fixture(self,Path(d))
            p=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'panel-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=p.stdout+p.stderr
            self.assertIn('NOTHING_SHELL_PANEL_PASS',output,output);self.assertNotIn('NOTHING_SHELL_PANEL_FAIL',output)
            self.assertNotIn('WARN scene:',output)
            self.assertNotIn('ReferenceError:',output)
            self.assertTrue(marker.is_file(),'Pinned application did not execute')
            data=config.read(Path(d)/'config/settings.json')
            self.assertEqual(data['clockFormat'],'12h');self.assertFalse(data['showDesktopClock'])
