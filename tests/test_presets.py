"""Every bundled recipe is a complete, portable and reversible style."""
import json,tempfile,unittest
from pathlib import Path
from nothing import config,design
from nothing.presets import PRESETS,STYLE_KEYS,catalog

class PresetTests(unittest.TestCase):
    def test_all_recipes_validate_are_unique_and_reversible(self):
        self.assertGreaterEqual(len(PRESETS),24)
        seen=set()
        for key,recipe in PRESETS.items():
            with self.subTest(preset=key),tempfile.TemporaryDirectory() as directory:
                self.assertEqual(set(recipe),set(STYLE_KEYS))
                config.validate({**config.DEFAULTS,**recipe})
                signature=json.dumps(recipe,sort_keys=True);self.assertNotIn(signature,seen);seen.add(signature)
                path=Path(directory)/'settings.json'
                # Begin from a non-default, valid appearance so each recipe changes something.
                config.change('accent','#123456',path)
                before=config.read(path)
                proposal=design.plan('preset:'+key,path)
                self.assertEqual(proposal['changes'],recipe)
                self.assertEqual(config.read(path),before,'preview mutated config')
                result=design.apply(proposal,path)
                self.assertEqual({k:result[k] for k in STYLE_KEYS},recipe)
                self.assertEqual(design.plan(design.export(path),path)['changes'],recipe)
                self.assertEqual(design.undo(path),before)
    def test_switching_recipe_restores_fields_and_preserves_privacy(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            config.change('favorites',['custom-app'],path);config.change('doNotDisturb',True,path)
            design.apply(design.plan('preset:game-focus',path),path)
            self.assertFalse(config.read(path)['showDesktopClock'])
            restored=design.apply(design.plan('preset:signal',path),path)
            self.assertTrue(restored['showDesktopClock']);self.assertTrue(restored['showPinnedApps'])
            self.assertFalse(restored['reducedMotion'])
            self.assertEqual(restored['favorites'],['custom-app']);self.assertTrue(restored['doNotDisturb'])
    def test_catalog_names_and_aliases_are_usable_without_shared_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            for item in catalog():
                self.assertEqual(design.plan(item['name'],path)['changes'],PRESETS[item['id']])
                for alias in item['aliases']:
                    self.assertEqual(design.plan(alias,path)['changes'],PRESETS[item['id']])
            altered=catalog();altered[0]['settings']['theme']='invalid'
            self.assertNotEqual(catalog()[0]['settings']['theme'],'invalid')
            self.assertEqual(design.plan('preset:paper, червоний, панель знизу',path)['changes']['accent'],'#ef655b')
            for bad in ('preset:unknown','preset:../../escape'):
                with self.assertRaises(ValueError):design.plan(bad,path)
