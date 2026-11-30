import shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_foundation import ROOT,LaunchTests
fixture=LaunchTests.fixture
del LaunchTests

class UsabilityTests(unittest.TestCase):
    def test_guided_appearance_preview_apply_undo_and_navigation(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=fixture(self,Path(d))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'usability-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=result.stdout+result.stderr
            self.assertIn('USABILITY_PASS',output,output)
            for bad in ('USABILITY_FAIL','WARN scene:','ReferenceError:','Error:'):self.assertNotIn(bad,output,output)
