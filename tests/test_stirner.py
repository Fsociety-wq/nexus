import shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_foundation import ROOT,LaunchTests
from nothing.session import build_environment
fixture=LaunchTests.fixture
del LaunchTests

class StirnerTests(unittest.TestCase):
    def test_shortcut_command_is_fixed_and_scoped(self):
        env=build_environment(ROOT,True,{'PATH':'/usr/bin','NOTHING_SHELL_DEV_HOME':'/tmp/nothing-stirner-fixture'})
        self.assertIn('call nothing stirner',env['NOTHING_SHELL_STIRNER_COMMAND'])
        self.assertEqual((ROOT/'hypr/hyprland.lua').read_text().count("'SUPER + CTRL + N'"),1)
    def test_portrait_escape_click_and_auto_close_in_real_qml(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=fixture(self,Path(d))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'stirner-test.qml')],env=env,capture_output=True,text=True,timeout=12)
            output=result.stdout+result.stderr
            self.assertIn('STIRNER_PASS',output,output)
            for bad in ('STIRNER_FAIL','WARN scene:','ReferenceError:','Error:'):self.assertNotIn(bad,output,output)
