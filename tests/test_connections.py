import shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_foundation import ROOT,LaunchTests
fixture=LaunchTests.fixture
del LaunchTests

class ConnectionTests(unittest.TestCase):
    def test_qml_wifi_password_radio_and_paired_bluetooth(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=fixture(self,Path(d))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'connections-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=result.stdout+result.stderr
            self.assertIn('CONNECTIONS_PASS',output,output)
            for bad in ('CONNECTIONS_FAIL','WARN scene:','ReferenceError:','Error:'):self.assertNotIn(bad,output,output)
