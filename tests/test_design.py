import json, os, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from test_foundation import ROOT
from nothing import config, design, appearance
from nothing.install import install, upgrade

class DesignTests(unittest.TestCase):
    def test_description_preview_atomic_apply_and_undo_preserve_other_settings(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json'
            plan=design.plan('світла, блакитний, панель знизу, м’які кути, без анімацій',path)
            self.assertFalse(path.exists())
            self.assertEqual(plan['changes']['panelPosition'],'bottom')
            result=design.apply(plan,path)
            self.assertEqual((result['theme'],result['roundness'],result['animations']),('light',32,'off'))
            config.change('doNotDisturb',True,path)
            old=design.undo(path)
            self.assertTrue(old['doNotDisturb']);self.assertEqual(old['theme'],'dark')
    def test_stale_proposal_and_undo_never_overwrite_new_appearance(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';proposal=design.plan('paper',path)
            config.change('accent','#123456',path)
            with self.assertRaises(ValueError):design.apply(proposal,path)
            design.apply(design.plan('paper',path),path)
            config.change('theme','dark',path)
            with self.assertRaises(ValueError):design.undo(path)
            self.assertEqual(config.read(path)['theme'],'dark')
    def test_capsule_roundtrip_rejects_privacy_and_commands(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json'
            design.apply(design.plan('Orbit, original icons',path),path)
            capsule=design.export(path)
            self.assertEqual(design.plan(capsule,path)['changes']['iconStyle'],'original')
            self.assertNotIn('favorites',design.plan(capsule,path)['changes'])
            for changes in ({'exec':'rm -rf'}, {'favorites':[]}, {'roundness':100}, {'animations':'arbitrary'}):
                with self.assertRaises(ValueError):design.apply({'changes':changes},path)
            for prompt in ('run arbitrary program', 'NS1-not-a-capsule', ''):
                with self.assertRaises(ValueError):design.plan(prompt,path)
            with self.assertRaises(ValueError):design.plan('red '*300,path)
    def test_plain_session_exec_survives_login_manager_expansion(self):
        with tempfile.TemporaryDirectory() as d:
            prefix=Path(d)/'local';entry=install(ROOT,prefix)
            command=next(line[5:] for line in entry.read_text().splitlines() if line.startswith('Exec='))
            self.assertEqual(command,str(prefix/'bin/nothing-session'))
            # Plasma Login Manager's installed wayland-session ends in `exec $@`.
            script=Path(d)/'session';script.write_text('#!/bin/sh\nexec $@\n')
            env={**os.environ,'WAYLAND_DISPLAY':'','DISPLAY':'','HYPRLAND_INSTANCE_SIGNATURE':''}
            p=subprocess.run(['/bin/sh',str(script),command,'--dry-run'],env=env,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertTrue(json.loads(p.stdout)['privateBus'])
    def test_upgrade_keeps_backup_and_refuses_edits(self):
        with tempfile.TemporaryDirectory() as d:
            prefix=Path(d)/'local';install(ROOT,prefix)
            upgrade(ROOT,prefix)
            backups=list((prefix/'share/nothing-shell').glob('.previous-*'))
            self.assertEqual(len(backups),1)
            self.assertTrue((backups[0]/'share/nothing-shell/app/VERSION').exists())
            app=prefix/'share/nothing-shell/app/VERSION';app.write_text('my-edits')
            with self.assertRaises(ValueError):upgrade(ROOT,prefix)
            self.assertEqual(app.read_text(),'my-edits')
    def test_upgrade_rolls_back_if_replacement_fails(self):
        with tempfile.TemporaryDirectory() as d:
            prefix=Path(d)/'local';install(ROOT,prefix)
            before=(prefix/'share/nothing-shell/installation.json').read_bytes()
            with patch('nothing.install.install',side_effect=OSError('full disk')):
                with self.assertRaises(OSError):upgrade(ROOT,prefix)
            self.assertEqual((prefix/'share/nothing-shell/installation.json').read_bytes(),before)
            self.assertTrue((prefix/'bin/nothing-session').is_file())
    def test_preflight_error_has_persistent_private_log(self):
        with tempfile.TemporaryDirectory() as d:
            env={**os.environ,'XDG_STATE_HOME':d,'WAYLAND_DISPLAY':'active-parent'}
            p=subprocess.run(['python3',str(ROOT/'scripts/nothing-start'),'--session'],env=env,capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0)
            state=Path(d)/'nothing-shell';status=json.loads((state/'last-start.json').read_text())
            log=state/status['log']
            self.assertIn('Use --nested',log.read_text())
            self.assertEqual(log.stat().st_mode & 0o777,0o600)

    def test_compositor_sync_is_scoped_and_contains_only_validated_values(self):
        with patch.dict(os.environ, {'NOTHING_SHELL_SESSION_KIND':'','HYPRLAND_INSTANCE_SIGNATURE':'other'}), patch('nothing.appearance.subprocess.run') as run:
            self.assertEqual(appearance.sync(config.DEFAULTS),'');run.assert_not_called()
        text=appearance.lua({**config.DEFAULTS,'reducedMotion':True,'accent':'#123456'})
        self.assertIn('enabled=false',text);self.assertIn('rgba(123456ff)',text)
        with self.assertRaises(ValueError):appearance.lua({**config.DEFAULTS,'accent':"');os.execute('bad')"})
        with patch.dict(os.environ, {'NOTHING_SHELL_SESSION_KIND':'nested','HYPRLAND_INSTANCE_SIGNATURE':'own'}), patch('nothing.appearance.subprocess.run',side_effect=subprocess.TimeoutExpired('hyprctl',3)):
            self.assertIn('unavailable',appearance.sync(config.DEFAULTS))
    def test_generated_live_lua_is_accepted_by_native_parser(self):
        import shutil
        if not shutil.which('Hyprland'):self.skipTest('Hyprland unavailable')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'hyprland.lua'
            path.write_text((ROOT/'hypr/hyprland.lua').read_text()+'\n'+appearance.lua({**config.DEFAULTS,'animations':'enhanced','roundness':32}))
            result=subprocess.run(['Hyprland','--verify-config','-c',str(path)],env={**os.environ,'XDG_RUNTIME_DIR':d},capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('config ok',result.stdout)
