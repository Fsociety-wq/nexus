import shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_foundation import ROOT,LaunchTests
from nothing import config,design
fixture=LaunchTests.fixture
del LaunchTests

class MediaTests(unittest.TestCase):
    def test_widget_opt_in_and_style_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text('{"version":1}')
            original=path.read_bytes();self.assertFalse(config.read(path)['showMediaWidget']);self.assertEqual(path.read_bytes(),original)
            with self.assertRaises(config.ConfigError):config.validate({'showMediaWidget':1})
            config.change('showMediaWidget',True,path)
            result=design.apply(design.plan('preset:signal',path),path)
            self.assertTrue(result['showMediaWidget'])
    def test_real_qml_controls_disconnect_and_stale_seek(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=fixture(self,Path(d))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'media-test.qml')],env=env,capture_output=True,text=True,timeout=12)
            output=result.stdout+result.stderr
            self.assertIn('MEDIA_PASS',output,output)
            for bad in ('MEDIA_FAIL','WARN scene:','ReferenceError:','Error:'):self.assertNotIn(bad,output,output)
