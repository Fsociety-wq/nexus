"""Isolated KDE writes, restoration, imports and catalog adapter coverage."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['QT_QUICK_BACKEND']='software'
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QEventLoop,QTimer
from PySide6.QtWidgets import QApplication
from kde_appearance import KDEAppearance, ICON_KEYS, FONT_KEYS, EFFECTS
from appearance_assets import installed_icons,installed_themes,theme_icon,import_icons,import_font
from install_core import available_route,recipe,tracked_paths,roots
from install_worker import PACKAGE_MAP


class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def wait(self,launch):
        loop=QEventLoop();result=[]
        def done(*args):result.extend(args);loop.quit()
        launch(done)
        if not result:
            timer=QTimer();timer.setSingleShot(True);timer.timeout.connect(loop.quit);timer.start(10000)
            loop.exec();timer.stop()
        self.assertTrue(result,'Operation timed out')
        return result

    def backend(self,root):
        bus=root/'bus'
        bus.write_text('''#!/usr/bin/python3
import sys,json,os
from pathlib import Path
root=Path(os.environ['XDG_CONFIG_HOME'])
p=root/'effects.json'
loaded=json.loads(p.read_text()) if p.exists() else ['blur','fade']
a=sys.argv; method=a[3]; name=a[4] if len(a)>4 else ''
if method.endswith('Properties.Get'):
    print('\\n'.join(['blur','fade','scale','wobblywindows'] if a[-1]=='listOfEffects' else loaded))
elif method.endswith('isEffectLoaded'): print(str(name in loaded).lower())
elif method.endswith('.loadEffect'):
    if name in loaded: print('false')
    else: loaded.append(name); print('true')
elif method.endswith('.unloadEffect'): loaded=[v for v in loaded if v!=name]
p.write_text(json.dumps(loaded))
''');bus.chmod(0o755)
        b=KDEAppearance(state_root=root/'backups');b.qdbus=str(bus)
        b.notify=lambda feature:None  # Do not emit signals to the user's real session.
        return b

    def test_icons_reapply_restore_and_preserve_other_settings(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'XDG_CONFIG_HOME':directory}):
            root=Path(directory);config=root/'kdeglobals'
            config.write_text('[Icons]\nTheme=breeze\n[Unrelated]\nKeep=yes\n')
            b=self.backend(root)
            for name in ['Papirus','Tela-dark']:
                okay,msg=self.wait(lambda cb:b.apply_settings('icons',{ICON_KEYS[0]:name},cb))
                self.assertTrue(okay,msg)
            backup=b.read_backup('icons')
            self.assertEqual(backup['keys'][0][3],'breeze')
            self.assertIn('Tela-dark',config.read_text())
            self.assertTrue(self.wait(lambda cb:b.restore('icons',cb))[0])
            self.assertIn('Theme=breeze',config.read_text());self.assertIn('Keep=yes',config.read_text())
            self.assertFalse(b.backup_file('icons').exists())

    def test_fonts_restore_missing_keys_without_touching_other_groups(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'XDG_CONFIG_HOME':directory}):
            root=Path(directory);config=root/'kdeglobals';config.write_text('[General]\nfont=old-font\nColorScheme=BreezeDark\n')
            b=self.backend(root)
            self.assertTrue(self.wait(lambda cb:b.apply_settings('fonts',{key:'test-font' for key in FONT_KEYS},cb))[0])
            self.assertTrue(self.wait(lambda cb:b.restore('fonts',cb))[0])
            text=config.read_text();self.assertIn('font=old-font',text);self.assertIn('ColorScheme=BreezeDark',text)
            self.assertNotIn('menuFont=',text)

    def test_effects_reapply_restore_and_unsupported_rejection(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'XDG_CONFIG_HOME':directory}):
            root=Path(directory);(root/'kwinrc').write_text('[Desktops]\nNumber=3\n')
            b=self.backend(root)
            self.assertTrue(self.wait(b.refresh_effects)[0]);self.assertIn('fade',b.loaded)
            for _ in range(2):
                okay,msg=self.wait(lambda cb:b.apply_effects({'fade':False,'scale':True,'blur':True},cb))
                self.assertTrue(okay,msg)
            self.assertEqual(set(json.loads((root/'effects.json').read_text())),{'scale','blur'})
            before=(root/'kwinrc').read_text()
            self.assertFalse(self.wait(lambda cb:b.apply_effects({'imaginary':True},cb))[0])
            self.assertEqual((root/'kwinrc').read_text(),before)
            self.assertTrue(self.wait(lambda cb:b.restore('animations',cb))[0])
            self.assertEqual(set(json.loads((root/'effects.json').read_text())),{'fade','blur'})
            self.assertIn('Number=3',(root/'kwinrc').read_text())
            self.assertNotIn('scaleEnabled',(root/'kwinrc').read_text())

    def test_unavailable_kde_makes_no_changes(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'XDG_CONFIG_HOME':directory}):
            root=Path(directory);config=root/'kdeglobals';config.write_text('[Icons]\nTheme=breeze\n')
            b=self.backend(root);b.qdbus='/usr/bin/false'
            self.assertFalse(self.wait(lambda cb:b.apply_settings('icons',{ICON_KEYS[0]:'Other'},cb))[0])
            self.assertEqual(config.read_text(),'[Icons]\nTheme=breeze\n')
            self.assertFalse(b.backup_file('icons').exists())

    def make_icons(self,root,name='Demo',inherit=''):
        path=root/name;path.mkdir(parents=True)
        (path/'index.theme').write_text('[Icon Theme]\nName='+name+'\nDirectories=scalable/places\nInherits='+inherit+'\n')
        images=path/'scalable/places';images.mkdir(parents=True)
        return path,images

    def test_real_icon_preview_inheritance_inventory_and_import_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source,images=self.make_icons(root/'source')
            (images/'folder.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" fill="red"/></svg>')
            data=root/'data';target=import_icons(source,data)
            self.assertTrue((target/'index.theme').exists())
            (images/'folder.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><circle cx="32" cy="32" r="30" fill="blue"/></svg>')
            import_icons(source,data)
            self.assertEqual(len(list((data/'seasonal-overlay/icon-import-backups').glob('*/Demo'))),1)
            child,_=self.make_icons(data/'icons','Child','Demo')
            cursor=data/'icons/CursorOnly';cursor.mkdir();(cursor/'cursors').mkdir();(cursor/'index.theme').write_text('[Icon Theme]\nName=CursorOnly\n')
            with patch('appearance_assets.data_locations',return_value=[data]):
                inventory=installed_icons();self.assertNotIn('CursorOnly',inventory)
                pix=theme_icon('Child','folder',inventory).pixmap(64,64)
                self.assertFalse(pix.isNull());self.assertGreater(pix.toImage().pixelColor(32,32).blue(),200)
                self.assertTrue(theme_icon('Child','nonexistent',inventory).isNull())
            with self.assertRaises(ValueError):import_icons(source,source/'nested')

    def test_invalid_font_does_not_install(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);font=root/'bad.ttf';font.write_bytes(b'not a font')
            with self.assertRaises(ValueError):import_font(font,root/'data')
            self.assertFalse((root/'data').exists())

    def test_theme_inventory_and_adapters(self):
        entries=json.loads(Path('github_catalog.json').read_text())['entries']
        library=json.loads(Path('appearance_library.json').read_text())
        self.assertEqual(len(library['theme_analysis']),12)
        for entry in library['fonts']:self.assertEqual(PACKAGE_MAP['font:'+entry['id']],entry['package'])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'install.sh').write_text('#!/bin/bash\n');(root/'Makefile').write_text('install:\n\ttrue\n')
            for item in entries:
                if item.get('compatibility')=='legacy':self.assertIsNone(available_route(item))
                if available_route(item)=='icon-pack':
                    for variant in ['dark','light']:
                        route,commands,scripts,theme=recipe(item,root,variant)
                        self.assertEqual(commands[-1][-1],'Theme');self.assertFalse(theme)
                        self.assertIn(item['icon_'+variant],commands[-3])
            for project,name in [('fluent-kde','Fluent-dark'),('colloid-kde','Colloid-dark'),('mactahoe-theme','MacTahoe-Dark'),('lavanda-kde','Lavanda-Dark')]:
                item=next(e for e in entries if e['id']==project)
                path=root/'plasma/look-and-feel'/('com.github.vinceliuice.'+name);path.mkdir(parents=True)
                (path/'metadata.json').write_text(json.dumps({'KPlugin':{'Id':path.name,'Name':name}}))
                self.assertEqual(recipe(item,root)[-1],path.name)
            with patch('appearance_assets.data_locations',return_value=[root.parent]):
                # Discovery uses the actual Plasma hierarchy, not arbitrary directories.
                self.assertIsInstance(installed_themes(),dict)
            paths=tracked_paths('icon-pack',roots(root/'home'))
            self.assertTrue(all(p.name in ('kdeglobals','icons') for p in paths))

    def test_ui_unicode_preview_and_conflicting_effects(self):
        from types import SimpleNamespace
        from appearance_pages import TypographyIconsPage,AnimationsPage
        from PySide6.QtGui import QFont,QRawFont
        entries=json.loads(Path('github_catalog.json').read_text())['entries']
        with tempfile.TemporaryDirectory() as directory:
            b=KDEAppearance(state_root=Path(directory))
            panel=SimpleNamespace(c=SimpleNamespace(appearance=b),catalog_page=SimpleNamespace(items=entries),note=lambda text:None)
            fonts=TypographyIconsPage(panel)
            fonts.family.setCurrentFont(QFont('DejaVu Sans'))
            raw=QRawFont.fromFont(fonts.family.currentFont())
            if all(raw.supportsCharacter(ord(c)) for c in 'ҐґЄєІіЇї'):
                self.assertIn('підтримуються',fonts.glyphs.text())
            animation=AnimationsPage(panel)
            b.available=set(EFFECTS)
            for check in animation.checks.values():check.setEnabled(True)
            animation.checks['scale'].setChecked(True)
            animation.checks['fade'].setChecked(True)
            self.assertFalse(animation.checks['scale'].isChecked())
            animation.preset('quiet')
            self.assertFalse(animation.checks['wobblywindows'].isChecked())
            self.assertTrue(animation.checks['blur'].isChecked())
            animation.close();fonts.close()

if __name__=='__main__':unittest.main()
