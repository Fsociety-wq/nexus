import json,os,shutil,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from test_foundation import ROOT,LaunchTests
from nothing import devices,display_preview
fixture=LaunchTests.fixture
del LaunchTests

MONITOR={'name':'eDP-TEST','description':'Test screen','width':1920,'height':1080,'refreshRate':60.0,'scale':1.0,'x':0,'y':0,'transform':0,'mirrorOf':'none','currentFormat':'XRGB8888','colorManagementPreset':'srgb','availableModes':['1920x1080@60.00Hz','1280x720@60.00Hz']}

def fake_hypr(root,env):
    binary=root/'bin';binary.mkdir();log=root/'hypr-log'
    script=binary/'hyprctl';script.write_text('#!'+sys.executable+'\n'+'''import json,os,sys,re
from pathlib import Path
state=Path(os.environ['DEVICE_TEST_STATE'])
if sys.argv[1:]==['-j','monitors']: print(state.read_text() if state.exists() else os.environ['DEVICE_TEST_MONITOR'])
elif len(sys.argv)==3 and sys.argv[1]=='eval':
 with Path(os.environ['DEVICE_TEST_LOG']).open('a') as f:f.write(json.dumps(sys.argv[2])+'\\n')
 match=re.search(r"mode='([0-9]+)x([0-9]+)@([0-9.]+)',scale=([0-9.]+)",sys.argv[2])
 if match:
  data=json.loads(os.environ['DEVICE_TEST_MONITOR']);data[0].update(width=int(match[1]),height=int(match[2]),refreshRate=float(match[3]),scale=float(match[4]));state.write_text(json.dumps(data))
 print('ok')
else: sys.exit(2)
''');script.chmod(0o755)
    env.update(DEVICE_TEST_STATE=str(root/'monitor-state.json'),PATH=str(binary)+os.pathsep+env['PATH'],DEVICE_TEST_LOG=str(log),DEVICE_TEST_MONITOR=json.dumps([MONITOR]),NOTHING_SHELL_SESSION_KIND='nested',HYPRLAND_INSTANCE_SIGNATURE='device-fixture')
    return log

class DeviceTests(unittest.TestCase):
    def test_input_validation_persistence_and_failure_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'input.json'
            with patch('nothing.devices.input_path',return_value=path),patch('nothing.devices.hypr') as native:
                changed={**devices.INPUT_DEFAULTS,'keyboardLayout':'us,pl','keyboardSwitch':'ctrl_shift','naturalScroll':False}
                self.assertEqual(devices.input_apply(changed),changed)
                self.assertEqual(json.loads(path.read_text()),changed)
                with patch('nothing.devices.config.atomic_write',side_effect=OSError('disk full')):
                    with self.assertRaises(OSError):devices.input_apply({**changed,'keyboardLayout':'ua'})
                self.assertEqual(native.call_args.args,('eval',devices.input_lua(changed)))
            for data in ({'keyboardLayout':"us');os.execute('x')"},{'keyboardSwitch':'super_space'},{'keyboardSwitch':[]},{'pointerSpeed':True},{'pointerSpeed':101},{'tapToClick':1},{'unknown':1}):
                with self.assertRaises(ValueError):devices.checked_input(data)
    def test_monitor_bounds_mode_allowlist_and_parent_session_guard(self):
        with patch('nothing.devices.hypr',return_value=json.dumps([MONITOR])):
            monitors=devices.monitor_list()
        good={'name':'eDP-TEST','mode':'1280x720@60.00Hz','scale':1}
        self.assertEqual(devices.display_request(good,monitors)['name'],'eDP-TEST')
        for changed in ({'mode':'1920x1080; bad'},{'name':"eDP');os.execute('x')"},{'scale':True},{'scale':4},{'scale':3}):
            with self.assertRaises(ValueError):devices.display_request({**good,**changed},monitors)
        for raw in ([{**MONITOR,'transform':1}],[{**MONITOR,'mirrorOf':'DP-2'}],[{**MONITOR,'colorManagementPreset':'hdr'}],[{**MONITOR,'currentFormat':'XRGB2101010'}],[MONITOR,{**MONITOR,'name':'DP-2'}]):
            with patch('nothing.devices.hypr',return_value=json.dumps(raw)):
                self.assertTrue(all(not m['editable'] for m in devices.monitor_list()))
        with patch.dict(os.environ,{'NOTHING_SHELL_SESSION_KIND':'','HYPRLAND_INSTANCE_SIGNATURE':'parent'}),patch('nothing.devices.subprocess.run') as run:
            with self.assertRaises(RuntimeError):devices.hypr('eval','anything')
            run.assert_not_called()
    def test_display_timeout_and_failed_apply_restore_without_ui(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'NOTHING_SHELL_CONFIG_HOME':d,'HYPRLAND_INSTANCE_SIGNATURE':'fixture'}):
            calls=[];current=dict(MONITOR)
            def native(*args):
                if args==('-j','monitors'):return json.dumps([current])
                calls.append(args[1])
                if '1280x720' in args[1]:current.update(width=1280,height=720)
                else:current.update(width=1920,height=1080)
                return 'ok'
            with patch('nothing.devices.hypr',side_effect=native):
                result=display_preview.run({'name':'eDP-TEST','mode':'1280x720@60.00Hz','scale':1},duration=.02)
            self.assertEqual(result['phase'],'reverted');self.assertEqual(len(calls),2)
            self.assertIn('1280x720',calls[0]);self.assertIn('1920x1080',calls[1])
            def fail(*args):
                if args==('-j','monitors'):return json.dumps([MONITOR])
                if '1280x720' in args[1]:raise RuntimeError('rejected')
                return 'ok'
            with patch('nothing.devices.hypr',side_effect=fail):result=display_preview.run({'name':'eDP-TEST','mode':'1280x720@60.00Hz','scale':1},duration=.02)
            self.assertEqual(result['phase'],'reverted');self.assertIn('rejected',result['message'])
    def test_independent_worker_keep_and_parallel_preview_guard(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env={**os.environ,'NOTHING_SHELL_CONFIG_HOME':str(root/'profile')};fake_hypr(root,env)
            with patch.dict(os.environ,env,clear=True):
                started=display_preview.begin(ROOT,{'name':'eDP-TEST','mode':'1280x720@60.00Hz','scale':1})
                token=started['token']
                try:
                    with self.assertRaisesRegex(RuntimeError,'Інший перегляд'):display_preview.begin(ROOT,{'name':'eDP-TEST','mode':'1920x1080@60.00Hz','scale':1})
                    display_preview.decide(token,'keep')
                    until=time.monotonic()+3
                    while time.monotonic()<until:
                        state=display_preview.status(token)
                        if state['phase']!='pending':break
                        time.sleep(.05)
                    self.assertEqual(state['phase'],'kept')
                    with self.assertRaises(ValueError):display_preview.decide(token,'keep')
                    with patch.dict(os.environ,{'HYPRLAND_INSTANCE_SIGNATURE':'other'}),self.assertRaises(ValueError):display_preview.status(token)
                finally:
                    if display_preview.status(token)['phase']=='pending':display_preview.decide(token,'revert')
    def test_generated_lua_parses_and_startup_exports_only_validated_values(self):
        from nothing.session import build_environment
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);(path/'input.json').write_text(json.dumps({**devices.INPUT_DEFAULTS,'keyboardSwitch':'ctrl_shift','pointerSpeed':25}))
            env=build_environment(ROOT,False,{'NOTHING_SHELL_CONFIG_HOME':d,'PATH':'/usr/bin'})
            self.assertEqual(env['NOTHING_SHELL_KB_SWITCH'],'grp:ctrl_shift_toggle')
            self.assertNotIn('NOTHING_SHELL_INPUT_LUA',env)
            if not shutil.which('Hyprland'):return
            lua=(ROOT/'hypr/hyprland.lua').read_text()
            for layout in devices.LAYOUTS:
                for switch in devices.SWITCHES:lua+='\n'+devices.input_lua({**devices.INPUT_DEFAULTS,'keyboardLayout':layout,'keyboardSwitch':switch})
            with patch('nothing.devices.hypr',return_value=json.dumps([MONITOR])):m=devices.monitor_list()[0]
            lua+='\n'+devices.monitor_lua(m,'1280x720@60.00Hz',1.25)
            script=path/'test.lua';script.write_text(lua)
            r=subprocess.run(['Hyprland','--verify-config','-c',str(script)],env={**os.environ,'XDG_RUNTIME_DIR':d},capture_output=True,text=True,timeout=15)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)

    def test_qml_input_apply_and_display_confirmation_with_fake_compositor(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env,_=fixture(self,root);fake_hypr(root,env)
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'devices-test.qml')],env=env,capture_output=True,text=True,timeout=20)
            output=result.stdout+result.stderr
            self.assertIn('DEVICES_PASS',output,output)
            for bad in ('DEVICES_FAIL','WARN scene:','ReferenceError:','Error:'):self.assertNotIn(bad,output,output)
            self.assertEqual(json.loads((root/'config/input.json').read_text())['keyboardLayout'],'us,pl')

    def test_parent_exit_does_not_cancel_independent_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env={**os.environ,'NOTHING_SHELL_CONFIG_HOME':str(root/'profile')};log=fake_hypr(root,env)
            scripts=root/'scripts';scripts.mkdir()
            # Test wrapper runs the production worker with a short deadline.
            (scripts/'display-preview').write_text('import sys,json\nsys.path.insert(0,'+repr(str(ROOT))+')\nfrom nothing.display_preview import run\nrun(json.loads(sys.argv[1]),duration=.2)\n')
            request={'name':'eDP-TEST','mode':'1280x720@60.00Hz','scale':1}
            code='import sys,json;from pathlib import Path;sys.path.insert(0,'+repr(str(ROOT))+');from nothing.display_preview import begin;print(json.dumps(begin(Path('+repr(str(root))+'),'+repr(request)+')))'
            result=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,timeout=8)
            self.assertEqual(result.returncode,0,result.stderr)
            token=json.loads(result.stdout)['token']
            record=root/'profile/display-preview'/(token+'.json')
            until=time.monotonic()+4
            while time.monotonic()<until:
                state=json.loads(record.read_text())
                if state['phase']=='reverted':break
                time.sleep(.05)
            self.assertEqual(state['phase'],'reverted')
            self.assertIn('1920x1080',json.loads(log.read_text().splitlines()[-1]))
