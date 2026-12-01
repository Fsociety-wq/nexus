import shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_foundation import ROOT,LaunchTests
fixture=LaunchTests.fixture
del LaunchTests

class AudioTests(unittest.TestCase):
    def test_qml_routing_mute_microphone_streams_and_disconnects(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=fixture(self,Path(d))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'audio-test.qml')],env=env,capture_output=True,text=True,timeout=12)
            output=result.stdout+result.stderr
            self.assertIn('AUDIO_PASS',output,output)
            for bad in ('AUDIO_FAIL','WARN scene:','ReferenceError:','Error:'):self.assertNotIn(bad,output,output)
