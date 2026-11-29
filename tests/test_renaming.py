"""Keep user data intact when moving from NEXUS to Nothing Shell."""
import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nothing import config

class RenameTests(unittest.TestCase):
    def test_legacy_default_config_is_copied_only_on_explicit_save(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'XDG_CONFIG_HOME':d},clear=True):
            old=Path(d)/'nexus-shell/settings.json';old.parent.mkdir()
            old.write_text(json.dumps({'version':1,'theme':'light','favorites':['kitty']}));before=old.read_bytes()
            target=config.config_path();self.assertEqual(target,Path(d)/'nothing-shell/settings.json')
            self.assertEqual(config.read()['theme'],'light');self.assertFalse(target.exists())
            changed=config.change('clockFormat','12h')
            self.assertEqual(changed['theme'],'light');self.assertEqual(changed['favorites'],['kitty'])
            self.assertTrue(target.is_file());self.assertEqual(old.read_bytes(),before)
            target.write_text('invalid')
            with self.assertRaises(config.ConfigError):config.read()
            self.assertEqual(old.read_bytes(),before)
    def test_old_command_and_config_override_remain_usable(self):
        with tempfile.TemporaryDirectory() as d:
            env={key:value for key,value in os.environ.items() if not key.startswith('NOTHING_SHELL_')}
            env['NEXUS_CONFIG_HOME']=d
            p=subprocess.run([str(ROOT/'scripts/nexusctl'),'config','set','theme','"light"'],env=env,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr+p.stdout)
            self.assertEqual(json.loads(p.stdout)['config']['theme'],'light')
            self.assertTrue((Path(d)/'settings.json').is_file())
            self.assertTrue((ROOT/'scripts/nothing-start').is_file())
            self.assertIn('Name=Nothing Shell',(ROOT/'session/nothing-shell.desktop.in').read_text())
