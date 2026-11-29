"""Regression tests for launch ordering, session isolation and recovery tooling."""
import json,os,shlex,signal,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nothing.session import build_environment,stop_group
from nothing.diagnostics import qml_result,report,Check,version_check
from test_foundation import LaunchTests
make_fixture=LaunchTests.fixture
del LaunchTests

class ReliabilityTests(unittest.TestCase):
    def test_restart_command_targets_only_project_and_refuses_parent_desktop(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);binpath=root/'bin';binpath.mkdir();events=root/'events.jsonl'
            executable=binpath/'quickshell'
            executable.write_text('#!'+sys.executable+'\nimport json,sys\nfrom pathlib import Path\nwith Path('+repr(str(events))+').open("a") as f:f.write(json.dumps(sys.argv[1:])+"\\n")\nif "health" in sys.argv:sys.exit(1)\n')
            executable.chmod(0o755)
            env={**os.environ,'PATH':str(binpath),'HYPRLAND_INSTANCE_SIGNATURE':'owned-test-instance','NOTHING_SHELL_SESSION_KIND':'nested','NOTHING_SHELL_DEV_HOME':str(root/'dev')}
            result=subprocess.run([sys.executable,str(ROOT/'scripts/restart-shell')],env=env,capture_output=True,text=True,timeout=8)
            self.assertEqual(result.returncode,0,result.stderr)
            for _ in range(50):
                rows=[json.loads(x) for x in events.read_text().splitlines()]
                if any('--no-duplicate' in row for row in rows):break
                time.sleep(.02)
            self.assertTrue(any('--no-duplicate' in row for row in rows),rows)
            self.assertTrue(all(str(ROOT) in row for row in rows),rows)
            before=events.read_bytes();env.pop('HYPRLAND_INSTANCE_SIGNATURE')
            refused=subprocess.run([sys.executable,str(ROOT/'scripts/restart-shell')],env=env,capture_output=True,text=True,timeout=5)
            self.assertNotEqual(refused.returncode,0);self.assertEqual(events.read_bytes(),before)
    def test_lazy_panel_failure_can_retry_and_unload_in_real_qml(self):
        import shutil
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            env,_=make_fixture(self,Path(d))
            p=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'recovery-test.qml')],env=env,capture_output=True,text=True,timeout=10)
            output=p.stdout+p.stderr
            self.assertIn('NOTHING_SHELL_RECOVERY_PASS',output,output)
            self.assertNotIn('NOTHING_SHELL_RECOVERY_FAIL',output)
            self.assertNotIn('TypeError:',output)
    def test_configuration_lock_timeout_is_bounded_and_keeps_file(self):
        from nothing import config
        import fcntl
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/'settings.json';config.change('theme','dark',path);before=path.read_bytes()
            with (root/'.settings.lock').open('a') as held:
                fcntl.flock(held,fcntl.LOCK_EX)
                with patch('nothing.config.LOCK_TIMEOUT',.075):
                    with self.assertRaisesRegex(config.ConfigError,'Settings are busy'):config.change('theme','light',path)
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(config.change('theme','light',path)['theme'],'light')
    def test_nested_environment_cannot_reuse_parent_activation(self):
        original={'PATH':os.environ['PATH'],'WAYLAND_DISPLAY':'parent-socket','DBUS_SESSION_BUS_ADDRESS':'parent-bus','DBUS_STARTER_ADDRESS':'parent-starter','XDG_ACTIVATION_TOKEN':'secret-token','HYPRLAND_INSTANCE_SIGNATURE':'parent-signature','NOTHING_SHELL_DEV_HOME':'/tmp/nothing-custom-dev'}
        before=original.copy();env=build_environment(Path('/tmp/nothing path "quoted"'),True,original)
        self.assertEqual(original,before)
        self.assertEqual(env['WAYLAND_DISPLAY'],'parent-socket')
        for key in ('DBUS_SESSION_BUS_ADDRESS','DBUS_STARTER_ADDRESS','XDG_ACTIVATION_TOKEN','HYPRLAND_INSTANCE_SIGNATURE'):self.assertNotIn(key,env)
        self.assertEqual(env['NOTHING_SHELL_CONFIG_HOME'],'/tmp/nothing-custom-dev/config')
        self.assertEqual((env['LIBSEAT_BACKEND'],env['SEATD_SOCK']),('seatd','/dev/null'))
        self.assertEqual(shlex.split(env['NOTHING_SHELL_QS_COMMAND'])[-1],'/tmp/nothing path "quoted"')
        self.assertEqual(env['HYPRLAND_NO_SD_VARS'],'1')
    def test_stop_owned_group_escalates_without_global_kill(self):
        process=subprocess.Popen([sys.executable,'-c','import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);print("ready",flush=True);time.sleep(30)'],stdout=subprocess.PIPE,text=True,start_new_session=True)
        try:
            self.assertEqual(process.stdout.readline().strip(),'ready')
            start=time.monotonic();code=stop_group(process,timeout=.15)
            self.assertEqual(code,-signal.SIGKILL);self.assertLess(time.monotonic()-start,2)
        finally:
            if process.poll() is None:process.kill();process.wait()
            process.stdout.close()
    def test_doctor_does_not_confuse_crash_exit_with_readiness(self):
        self.assertEqual(version_check('quickshell','Quickshell 0.3.1',0).status,'blocked')
        self.assertEqual(version_check('Hyprland','Hyprland 0.57.2',0).status,'ok')
        self.assertEqual(version_check('Hyprland','unexpected output',0).status,'blocked')
        failed=qml_result('ERROR: Failed to load configuration\nExited with code 0')
        self.assertFalse(report(failed)['readyForNestedTest'])
        mismatched=qml_result('Quickshell was built against Qt 6.12.0\nNOTHING_SHELL_DOCTOR_OK')
        self.assertEqual([c.status for c in mismatched],['ok','warning'])
        self.assertFalse(report([*mismatched,Check('socket','blocked','Denied')])['readyForNestedTest'])
    def test_doctor_json_does_not_export_settings_or_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'settings.json').write_text('{"private":"NEVER_EXPORT_THIS"}')
            p=subprocess.run([sys.executable,str(ROOT/'scripts/doctor'),'--json'],env={**os.environ,'NOTHING_SHELL_CONFIG_HOME':d},capture_output=True,text=True,timeout=15)
            self.assertIn(p.returncode,(0,2),p.stderr)
            data=json.loads(p.stdout);self.assertEqual(data['schema'],1)
            self.assertNotIn('NEVER_EXPORT_THIS',p.stdout)
            self.assertEqual(p.returncode==0,data['readyForNestedTest'])
            self.assertTrue(any(c['name']=='qml-runtime' for c in data['checks']))
    def test_launched_app_succeeds_when_history_storage_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env,marker=make_fixture(self,root)
            blocked=root/'blocked';blocked.write_text('cannot be a config directory');env['NOTHING_SHELL_CONFIG_HOME']=str(blocked)
            p=subprocess.run([sys.executable,str(ROOT/'scripts/nothingctl'),'launch','nothing-alpha'],capture_output=True,text=True,env=env,timeout=10)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            data=json.loads(p.stdout);self.assertTrue(data['launched']);self.assertIn('warning',data)
            for _ in range(50):
                if marker.exists():break
                time.sleep(.02)
            self.assertTrue(marker.is_file())
    def test_launcher_signal_cancels_only_owned_child_and_reports_exit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);binpath=root/'bin';binpath.mkdir();marker=root/'child.pid'
            child='#!'+sys.executable+'\nimport os,signal,time\nfrom pathlib import Path\nPath('+repr(str(marker))+').write_text(str(os.getpid()))\nsignal.signal(signal.SIGTERM,signal.SIG_IGN)\ntime.sleep(30)\n'
            for name in ('Hyprland','quickshell','dbus-run-session'):
                p=binpath/name;p.write_text(child);p.chmod(0o755)
            env={**os.environ,'PATH':str(binpath),'NOTHING_SHELL_DEV_HOME':str(root/'dev'),'WAYLAND_DISPLAY':'test-parent'}
            process=subprocess.Popen([sys.executable,str(ROOT/'scripts/nothing-start'),'--nested'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                deadline=time.monotonic()+3
                while not marker.exists() and time.monotonic()<deadline:time.sleep(.02)
                self.assertTrue(marker.exists())
                process.terminate();stdout,stderr=process.communicate(timeout=8)
                self.assertEqual(process.returncode,130,stdout+stderr)
                pid=int(marker.read_text())
                with self.assertRaises(ProcessLookupError):os.kill(pid,0)
                self.assertTrue(list((root/'dev/logs').glob('*.log')))
            finally:
                if process.poll() is None:process.kill();process.wait()
                process.stdout.close();process.stderr.close()

