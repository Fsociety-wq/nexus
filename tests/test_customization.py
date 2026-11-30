import json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_foundation import ROOT,LaunchTests
from nothing import config,design
from nothing.session import build_environment
fixture=LaunchTests.fixture
del LaunchTests

class CustomizationTests(unittest.TestCase):
    def test_performance_migration_validation_and_style_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text('{"version":1,"iconStyle":"original"}')
            old=path.read_bytes();data=config.read(path)
            self.assertEqual(data['performance'],'balanced');self.assertFalse(data['showFocusWidget'])
            self.assertEqual(path.read_bytes(),old)
            for invalid in ('turbo',True,0,{},[]):
                with self.assertRaises(config.ConfigError):config.validate({'performance':invalid})
            with self.assertRaises(config.ConfigError):config.validate({'showFocusWidget':1})
            config.change('performance','eco',path);config.change('showFocusWidget',True,path)
            result=design.apply(design.plan('preset:signal',path),path)
            self.assertEqual(result['performance'],'eco');self.assertTrue(result['showFocusWidget'])
    def test_session_eco_disables_compositor_motion_without_changing_user_choice(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';config.change('performance','eco',path)
            env=build_environment(ROOT,False,{'NOTHING_SHELL_CONFIG_HOME':d,'PATH':'/usr/bin'})
            self.assertEqual(env['NOTHING_SHELL_PERFORMANCE'],'eco');self.assertEqual(env['NOTHING_SHELL_ANIMATIONS'],'off')
            self.assertEqual(config.read(path)['animations'],'balanced')
    def test_real_timer_lifecycle_and_eco_tiles(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=fixture(self,Path(d))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'customization-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=result.stdout+result.stderr
            self.assertIn('CUSTOM_PASS',output,output)
            for failure in ('CUSTOM_FAIL','WARN scene:','ReferenceError:','Error:'):
                self.assertNotIn(failure,output,output)
