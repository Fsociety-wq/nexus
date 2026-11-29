import json,os,shutil,subprocess,sys,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from nothing import actions
from nothing.session_services import start_services
from test_foundation import LaunchTests
fixture=LaunchTests.fixture
del LaunchTests

class SessionReleaseTests(unittest.TestCase):
    def test_power_guard_and_confirmation_never_call_privileged_service_in_nested(self):
        with patch.dict(os.environ,{'HYPRLAND_INSTANCE_SIGNATURE':'fixture','NOTHING_SHELL_SESSION_KIND':'nested'}),patch('nothing.actions.logind') as bus:
            self.assertFalse(actions.capabilities()['poweroff'])
            with self.assertRaises(RuntimeError):actions.perform('poweroff',ROOT,confirmed=True)
            with self.assertRaises(ValueError):actions.perform('logout',ROOT)
            bus.assert_not_called()
        with patch('nothing.actions.capabilities',return_value={'poweroff':True}),patch('nothing.actions.logind') as bus:
            with self.assertRaises(ValueError):actions.perform('poweroff',ROOT)
            actions.perform('poweroff',ROOT,confirmed=True);bus.assert_called_once_with('PowerOff','true')
    def test_companions_only_start_on_owned_private_bus_and_skip_owner(self):
        import io
        with patch('nothing.session_services.subprocess.Popen') as spawn:
            with self.assertRaises(RuntimeError):start_services(io.StringIO(),{})
            spawn.assert_not_called()
        with patch('nothing.session_services.service_plan',return_value=[{'name':'portal','available':True,'command':['portal']}]),patch('nothing.session_services.owner',return_value=True),patch('nothing.session_services.subprocess.Popen') as spawn:
            self.assertEqual(start_services(io.StringIO(),{'NOTHING_SHELL_PRIVATE_BUS':'1'}),[]);spawn.assert_not_called()
    def test_notification_and_session_components_in_real_qml(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=fixture(self,Path(d));env.pop('NOTHING_SHELL_PRIVATE_BUS',None)
            p=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'session-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=p.stdout+p.stderr
            self.assertIn('NOTHING_SESSION_PASS',output,output);self.assertNotIn('NOTHING_SESSION_FAIL',output);self.assertNotIn('WARN scene:',output)
    def test_release_is_reproducible_and_has_no_personal_data(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)
            a=subprocess.run([sys.executable,str(ROOT/'scripts/build-release'),str(out/'a')],capture_output=True,text=True,timeout=15)
            b=subprocess.run([sys.executable,str(ROOT/'scripts/build-release'),str(out/'b')],capture_output=True,text=True,timeout=15)
            self.assertEqual(a.returncode,0,a.stderr);self.assertEqual(b.returncode,0,b.stderr)
            first=json.loads(a.stdout);second=json.loads(b.stdout);self.assertEqual(first['sha256'],second['sha256'])
            with tarfile.open(out/'a'/first['archive']) as tar:
                names=tar.getnames();self.assertTrue(any(n.endswith('/VERSION') for n in names))
                self.assertFalse(any('/.dev/' in n or '/.git/' in n or '/__pycache__/' in n for n in names))
            shell=subprocess.run(['bash','-n',str(out/'a/PKGBUILD')],capture_output=True,text=True)
            self.assertEqual(shell.returncode,0,shell.stderr)
    def test_standalone_launcher_plan_uses_private_bus(self):
        with patch.dict(os.environ,{key:'' for key in ('DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE')}):
            p=subprocess.run([sys.executable,str(ROOT/'scripts/nothing-start'),'--session','--dry-run'],capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr);data=json.loads(p.stdout)
        self.assertEqual(data['command'][:2],['dbus-run-session','--']);self.assertTrue(data['privateBus'])
