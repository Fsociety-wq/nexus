import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
from glass import GlassManager, desired_config, EFFECT


class GlassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def wait_operation(self, launch):
        loop = QEventLoop()
        result = []
        def complete(okay, message):
            result.extend([okay, message])
            loop.quit()
        launch(complete)
        if not result:
            QTimer.singleShot(10000, loop.quit)
            loop.exec()
        self.assertTrue(result, 'Operation timed out')
        return result

    def fake_bus(self, directory):
        script = Path(directory)/'fake-qdbus'
        script.write_text('''#!/usr/bin/python3
import sys, os, json, configparser
from pathlib import Path
p=Path(os.environ['XDG_CONFIG_HOME'])/'effects.json'
loaded=json.loads(p.read_text()) if p.exists() else ['blur','wobblywindows']
a=sys.argv[1:]; method=a[2]; name=a[3] if len(a)>3 else ''
if 'Properties.Get' in method:
    print('\\n'.join(loaded))
elif method.endswith('.isEffectLoaded'):
    print(str(name in loaded).lower())
elif method.endswith('.loadEffect'):
    if name in loaded: print('false')
    else: loaded.append(name); print('true')
elif method.endswith('.unloadEffect'):
    loaded=[v for v in loaded if v!=name]
elif method.endswith('.reconfigure'):
    c=configparser.ConfigParser(); c.read(Path(os.environ['XDG_CONFIG_HOME'])/'kwinrc')
    for name,default in [('blur',True),('wobblywindows',False),('magiclamp',False),('seasonal-glass',False)]:
        enabled=c.getboolean('Plugins',name+'Enabled',fallback=default)
        if enabled and name not in loaded: loaded.append(name)
        if not enabled and name in loaded: loaded.remove(name)
p.write_text(json.dumps(loaded))
''')
        script.chmod(0o755)
        return str(script)

    def test_apply_reapply_restore_preserves_unrelated_config(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'XDG_CONFIG_HOME': directory}):
            config = Path(directory)/'kwinrc'
            original = '[Plugins]\nwobblywindowsEnabled=true\n\n[Desktops]\nNumber=2\n\n[Effect-blur]\nBlurStrength=4\n'
            config.write_text(original)
            manager = GlassManager(state_path=Path(directory)/'backup.json')
            manager.qdbus = self.fake_bus(directory)
            result = self.wait_operation(lambda cb: manager.apply(dict(active=94, inactive=86, blur=12, wobble=True, lamp=True), cb))
            self.assertTrue(result[0], result[1])
            backup = manager.backup.read_text()
            loaded = json.loads((Path(directory)/'effects.json').read_text())
            self.assertIn(EFFECT, loaded)
            self.assertIn('magiclamp', loaded)
            result = self.wait_operation(lambda cb: manager.apply(dict(active=90, inactive=80, blur=8, wobble=False, lamp=True), cb))
            self.assertTrue(result[0], result[1])
            self.assertEqual(manager.backup.read_text(), backup)
            result = self.wait_operation(manager.restore)
            self.assertTrue(result[0], result[1])
            self.assertFalse(manager.backup.exists())
            text = config.read_text()
            self.assertIn('Number=2', text)
            self.assertIn('BlurStrength=4', text)
            self.assertNotIn('ActiveOpacity', text)
            self.assertNotIn('magiclampEnabled', text)
            self.assertEqual(set(json.loads((Path(directory)/'effects.json').read_text())), {'blur', 'wobblywindows'})

    def test_unavailable_compositor_does_not_change_config(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'XDG_CONFIG_HOME': directory}):
            config = Path(directory)/'kwinrc'
            config.write_text('[Plugins]\nwobblywindowsEnabled=true\n')
            manager = GlassManager(state_path=Path(directory)/'backup.json')
            manager.qdbus = '/usr/bin/false'
            before = config.read_bytes()
            result = self.wait_operation(lambda cb: manager.apply({}, cb))
            self.assertFalse(result[0])
            self.assertEqual(before, config.read_bytes())
            self.assertFalse(manager.backup.exists())

    def test_missing_dbus_executable_reports_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = GlassManager(state_path=Path(directory)/'backup.json')
            manager.qdbus = str(Path(directory)/'missing-qdbus')
            result = self.wait_operation(lambda cb: manager.apply({}, cb))
            self.assertFalse(result[0])
            self.assertFalse(manager.backup.exists())

    def test_invalid_backup_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = GlassManager(state_path=Path(directory)/'backup.json')
            manager.backup.write_text('[]')
            result = self.wait_operation(manager.restore)
            self.assertFalse(result[0])
            self.assertTrue(manager.backup.exists())

    def test_script_window_lifecycle(self):
        source = Path(__file__).with_name('glass-effect')/'contents/code/main.js'
        program = '''
        const assert=require('assert'); const fs=require('fs');
        function signal(){return {slots:[],connect(f){this.slots.push(f)},emit(...a){this.slots.forEach(f=>f(...a))}}}
        const w={normalWindow:true,windowFullScreenChanged:signal()};
        const dock={dock:true}; const full={normalWindow:true,fullScreen:true};
        const effects={stackingOrder:[w,dock,full],activeWindow:w,
            windowAdded:signal(),windowClosed:signal(),windowActivated:signal()};
        const effect={configChanged:signal(),readConfig(k,d){return d}};
        const Effect={Opacity:1}; let n=0; const live=new Map();
        function set(spec){live.set(++n,spec);return n;} function cancel(id){live.delete(id);}
        eval(fs.readFileSync(process.argv[1],'utf8'));
        assert.equal(live.size,1); assert.equal([...live.values()][0].animations[0].to,.94);
        effects.activeWindow=null; effects.windowActivated.emit(null);
        assert.equal([...live.values()][0].animations[0].to,.86);
        w.fullScreen=true; w.windowFullScreenChanged.emit(w); assert.equal(live.size,0);
        w.fullScreen=false; w.windowFullScreenChanged.emit(w); assert.equal(live.size,1);
        effects.windowClosed.emit(w); assert.equal(live.size,0);
        '''
        result = subprocess.run(['node', '-e', program, str(source)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
