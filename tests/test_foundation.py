from __future__ import annotations
import concurrent.futures,copy,importlib.machinery,importlib.util,json,os,shutil,socket,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nothing import config
from nothing.install import install,uninstall

def cli(*args,env=None):
    return subprocess.run([sys.executable,str(ROOT/'scripts/nothingctl'),*args],capture_output=True,text=True,env=env,timeout=15)

class ConfigTests(unittest.TestCase):
    def test_defaults_match_and_partial_v1_migration(self):
        self.assertEqual(config.DEFAULTS,json.loads((ROOT/'config/defaults.json').read_text()))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';self.assertEqual(config.read(path),config.DEFAULTS)
            path.write_text('{"version":1,"theme":"light"}')
            data=config.read(path);self.assertEqual(data['theme'],'light');self.assertEqual(data['panelHeight'],60)
    def test_validation_and_unknown_versions(self):
        for key,value in [('theme','oops'),('panelHeight',True),('panelHeight',81),('accent','red; sh'),('favorites',['../secret']),('rememberRecents',1),('version',2)]:
            with self.subTest(key=key),self.assertRaises(config.ConfigError):config.validate({key:value})
        self.assertEqual(config.validate({'rememberRecents':False,'recents':['one']})['recents'],[])
    def test_corrupt_file_preserved_and_reset_backup(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text('broken')
            with self.assertRaises(config.ConfigError):config.change('theme','light',path)
            self.assertEqual(path.read_text(),'broken')
            config.reset(path);self.assertEqual(config.read(path),config.DEFAULTS)
            self.assertEqual(next(Path(d).glob('settings.before-reset-*.json')).read_text(),'broken')
    def test_atomic_failure_preserves_original(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';config.change('theme','light',path);before=path.read_bytes()
            with patch('nothing.config.os.replace',side_effect=OSError('simulated full disk')):
                with self.assertRaises(OSError):config.change('theme','dark',path)
            self.assertEqual(path.read_bytes(),before);self.assertFalse(list(Path(d).glob('.settings-*')))
    def test_concurrent_updates_do_not_lose_fields(self):
        with tempfile.TemporaryDirectory() as d:
            env={**os.environ,'NOTHING_SHELL_CONFIG_HOME':d}
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                outputs=list(pool.map(lambda args:cli('config','set',*args,env=env),[('theme','"light"'),('accent','"#91caff"'),('panelPosition','"bottom"'),('panelHeight','72')]))
            self.assertTrue(all(p.returncode==0 for p in outputs),[p.stdout for p in outputs])
            data=json.loads(cli('config','get',env=env).stdout)['config']
            self.assertEqual((data['theme'],data['panelPosition'],data['panelHeight']),('light','bottom',72))
            self.assertEqual((Path(d)/'settings.json').stat().st_mode & 0o777,0o600)

class LaunchTests(unittest.TestCase):
    def fixture(self,root):
        apps=root/'data/applications';apps.mkdir(parents=True)
        capture=root/'capture.py';capture.write_text('import json,sys\nfrom pathlib import Path\nPath(sys.argv[1]).write_text(json.dumps(sys.argv[2:]))\n')
        marker=root/'launched.json'
        # Desktop Exec quotes and field codes are handled by GIO. Metacharacters must remain literal.
        (apps/'nothing-alpha.desktop').write_text('[Desktop Entry]\nType=Application\nName=Nothing Alpha\nCategories=Development;\nExec='+sys.executable+' "'+str(capture)+'" "'+str(marker)+'" "two words" "$(touch SHOULD_NOT_EXIST)" %f\n')
        (apps/'nothing-beta.desktop').write_text('[Desktop Entry]\nType=Application\nName=Nothing Beta\nCategories=Utility;\nExec=/usr/bin/true\n')
        (apps/'nothing-hidden.desktop').write_text('[Desktop Entry]\nType=Application\nName=Nothing Hidden\nNoDisplay=true\nExec=/usr/bin/true\n')
        env={**os.environ,'XDG_DATA_HOME':str(root/'data'),'XDG_DATA_DIRS':str(root/'empty'),'NOTHING_SHELL_CONFIG_HOME':str(root/'config'),'NOTHING_SHELL_ROOT':str(ROOT),'QT_QPA_PLATFORM':'offscreen','QT_QUICK_CONTROLS_STYLE':'Basic','XDG_RUNTIME_DIR':str(root/'runtime')}
        for key in ('WAYLAND_DISPLAY','DISPLAY','DBUS_SESSION_BUS_ADDRESS','HYPRLAND_INSTANCE_SIGNATURE'):env.pop(key,None)
        (root/'runtime').mkdir(mode=0o700);return env,marker
    def test_gio_handles_quotes_fieldcodes_without_shell(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env,marker=self.fixture(root)
            result=cli('launch','nothing-alpha',env=env);self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            for _ in range(50):
                if marker.exists():break
                time.sleep(.02)
            self.assertEqual(json.loads(marker.read_text()),['two words','$(touch SHOULD_NOT_EXIST)'])
            self.assertFalse((ROOT/'SHOULD_NOT_EXIST').exists())
            bad=cli('launch','../../secret',env=env);self.assertNotEqual(bad.returncode,0)
            self.assertNotEqual(cli('launch','missing',env=env).returncode,0)
    def test_real_qml_modules_search_settings_and_gio(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env,marker=self.fixture(root)
            # Begin with empty favorites so the favorite round-trip is unambiguous.
            cli('config','set','favorites','[]',env=env)
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'functional-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=result.stdout+result.stderr
            self.assertIn('NOTHING_SHELL_TEST_PASS',output,output)
            self.assertNotIn('NOTHING_SHELL_TEST_FAIL',output)
            self.assertNotIn('Failed to load configuration',output)
            self.assertNotIn('WARN scene:',output)
            self.assertTrue(marker.is_file())

class InstallationTests(unittest.TestCase):
    def test_install_space_path_wrappers_uninstall_preserves_edits(self):
        with tempfile.TemporaryDirectory() as d:
            prefix=Path(d)/'local space';entry=install(ROOT,prefix)
            self.assertIn('nothing-session',entry.read_text());self.assertNotIn('@SESSION_EXEC@',entry.read_text())
            p=subprocess.run([str(prefix/'bin/nothing-shell'),'--dry-run'],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue(json.loads(p.stdout)['privateBus'])
            edited=prefix/'share/nothing-shell/app/config/defaults.json';edited.write_text('user edit')
            kept=uninstall(prefix);self.assertIn(str(edited),kept);self.assertEqual(edited.read_text(),'user edit')
            self.assertFalse((prefix/'bin/nothing-shell').exists())
    def test_conflicts_and_manifest_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            prefix=Path(d);(prefix/'bin').mkdir();(prefix/'bin/nothing-shell').write_text('mine')
            with self.assertRaises(ValueError):install(ROOT,prefix)
            self.assertEqual((prefix/'bin/nothing-shell').read_text(),'mine')
            base=prefix/'share/nothing-shell';base.mkdir(parents=True);manifest=base/'installation.json'
            manifest.write_text(json.dumps({'version':1,'files':{'../../outside':'oops'}}))
            with self.assertRaises(ValueError):uninstall(prefix)
            self.assertTrue(manifest.exists())

class NativeChecks(unittest.TestCase):
    def test_hyprland_lua_configuration(self):
        if not shutil.which('Hyprland'):self.skipTest('Hyprland unavailable')
        with tempfile.TemporaryDirectory() as d:
            env={**os.environ,'XDG_RUNTIME_DIR':d,'NOTHING_SHELL_ROOT':str(ROOT)}
            result=subprocess.run(['Hyprland','--verify-config','-c',str(ROOT/'hypr/hyprland.lua')],capture_output=True,text=True,env=env,timeout=15)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('config ok',result.stdout)
    def test_qml_parser_all_components(self):
        tool='/usr/lib/qt6/bin/qmlformat'
        if not Path(tool).exists():self.skipTest('Qt QML formatter unavailable')
        for path in ROOT.rglob('*.qml'):
            if any(part in ('.dev','dist','releases','studio') for part in path.parts):continue
            with self.subTest(path=path):
                p=subprocess.run([tool,str(path)],capture_output=True,text=True,timeout=10)
                self.assertEqual(p.returncode,0,p.stderr)
    def test_nested_bus_capability(self):
        with tempfile.TemporaryDirectory() as d:
            sock=socket.socket(socket.AF_UNIX)
            try:sock.bind(str(Path(d)/'probe'))
            except PermissionError:self.skipTest('Execution sandbox denies Unix sockets: nested Wayland/D-Bus integration must be tested outside it.')
            finally:sock.close()

if __name__=='__main__':unittest.main()
