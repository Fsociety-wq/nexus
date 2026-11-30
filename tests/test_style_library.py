import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from nothing import config,design,style_library
from nothing.presets import STYLE_KEYS

class StyleLibraryTests(unittest.TestCase):
    def test_save_preview_does_not_apply_and_roundtrip_preserves_privacy(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            config.change('favorites',['private-app'],path)
            before=path.read_bytes()
            draft=design.preview({'theme':'light','accent':'#9cdeb9'},path)
            key=style_library.save('Мій <стиль>',draft,path)
            self.assertEqual(path.read_bytes(),before)
            entry=design.catalog(path)[-1]
            self.assertTrue(entry['personal']);self.assertEqual(entry['id'],key)
            self.assertEqual(set(entry['settings']),set(STYLE_KEYS))
            proposal=design.plan('saved:'+key+', панель знизу',path)
            result=design.apply(proposal,path)
            self.assertEqual(result['theme'],'light');self.assertEqual(result['panelPosition'],'bottom')
            self.assertEqual(result['favorites'],['private-app'])
            self.assertNotIn('private-app',(path.parent/'style-library.json').read_text())
            style_library.remove(key,path)
            self.assertEqual(style_library.read(path),[])
            self.assertTrue((path.parent/'style-library-before-delete.json').exists())
            self.assertEqual(config.read(path),result)
    def test_stale_preview_duplicate_name_and_immutable_builtin_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            draft=design.plan('Orbit',path)
            config.change('accent','#123456',path)
            with self.assertRaises(ValueError):style_library.save('Stale',draft,path)
            style_library.save('Мій стиль',path=path)
            with self.assertRaises(ValueError):style_library.save(' мІй Стиль ',path=path)
            with self.assertRaises(ValueError):style_library.remove('signal',path)
            for name in ('', 'bad\nname', 'x'*49):
                with self.assertRaises(ValueError):style_library.save(name,path=path)
    def test_capacity_and_corrupt_library_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            with patch('nothing.style_library.LIMIT',1):
                style_library.save('One',path=path)
                with self.assertRaises(ValueError):style_library.save('Two',path=path)
            library=path.parent/'style-library.json';library.write_text('{broken')
            with self.assertRaises(ValueError):style_library.save('Keep',path=path)
            self.assertEqual(library.read_text(),'{broken')
    def test_draft_validation_and_stale_base(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            original=design.preview({'roundness':32},path)
            config.change('theme','light',path)
            with self.assertRaises(ValueError):design.preview({'roundness':30},path,original['base'])
            with self.assertRaises(ValueError):design.preview({'favorites':[]},path)
            self.assertEqual(config.read(path)['theme'],'light')

    def test_corrupt_personal_library_keeps_builtin_gallery_available(self):
        import os,subprocess
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'style-library.json';path.write_text('{broken')
            result=subprocess.run(['python3',str(root/'scripts/nothingctl'),'design','presets'],env={**os.environ,'NOTHING_SHELL_CONFIG_HOME':directory},capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            data=json.loads(result.stdout);self.assertEqual(len(data['presets']),24);self.assertTrue(data['warning'])
            self.assertEqual(path.read_text(),'{broken')
