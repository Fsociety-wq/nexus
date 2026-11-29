import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_QUICK_BACKEND'] = 'software'
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PySide6.QtCore import QSettings, QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
from catalog import CatalogPage, load_catalog
from color_schemes import ColorSchemes, find_schemes
from particle_effects import EXTRA_LABELS, advance
from preferences import set_autostart, autostart_enabled


class ExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def wait(self, done):
        loop = QEventLoop()
        poll = QTimer()
        poll.timeout.connect(lambda: loop.quit() if done() else None)
        poll.start(10)
        guard = QTimer()
        guard.setSingleShot(True)
        guard.timeout.connect(loop.quit)
        guard.start(8000)
        if not done():
            loop.exec()
        poll.stop()
        guard.stop()
        self.assertTrue(done(), 'Timed out')

    def test_catalog_sources_and_filters(self):
        data = load_catalog()
        self.assertEqual(len(data['entries']), 24)
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'settings.ini'), QSettings.Format.IniFormat)
            page = CatalogPage(SimpleNamespace(c=SimpleNamespace(settings=settings), note=lambda _: None))
            self.assertEqual(page.list.count(), 20)
            page.screenshots.request = lambda *args, **kwargs: None
            page.filter.setCurrentIndex(1)
            self.assertEqual(page.list.count(), 4)
            page.search.setText('end-4')
            self.assertEqual(page.list.count(), 1)
            page.search.setText('not-a-real-theme')
            self.assertIsNone(page.selected())
            self.assertFalse(page.download.isEnabled())
            page.deleteLater()

    def test_repository_clone_is_download_only(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source = base/'source'
            source.mkdir()
            (source/'README.md').write_text('Local test repository')
            (source/'install.sh').write_text('touch '+str(base/'INSTALLER_RAN'))
            git = shutil.which('git')
            subprocess.run([git, 'init', '-q', str(source)], check=True)
            subprocess.run([git, '-C', str(source), 'add', '.'], check=True)
            subprocess.run([git, '-C', str(source), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture'], check=True)
            wrapper = base/'git-test'
            wrapper.write_text('#!'+sys.executable+'\nimport os,sys,json\nfrom pathlib import Path\n'+
                f'Path({str(base/"args.json")!r}).write_text(json.dumps(sys.argv[1:]))\n'+
                f'os.execv({git!r}, [{git!r},"clone","--depth","1","--",{str(source)!r},sys.argv[-1]])\n')
            wrapper.chmod(0o755)
            settings = QSettings(str(base/'settings.ini'), QSettings.Format.IniFormat)
            messages = []
            page = CatalogPage(SimpleNamespace(c=SimpleNamespace(settings=settings), note=messages.append))
            page.root = base/'downloads'
            real_which = shutil.which
            with patch('catalog.shutil.which', side_effect=lambda name: str(wrapper) if name == 'git' else real_which(name)):
                page.clone()
                self.wait(lambda: page.staging is None)
            self.assertTrue((page.root/'catppuccin-kde/README.md').exists())
            self.assertFalse((base/'INSTALLER_RAN').exists())
            args = json.loads((base/'args.json').read_text())
            self.assertIn('https://github.com/catppuccin/kde.git', args)
            self.assertFalse(any(page.root.glob('.partial-*')))
            self.assertTrue(page.open_folder.isEnabled())
            page.deleteLater()

    def test_extra_particles_and_control_integration(self):
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'settings.ini'), QSettings.Format.IniFormat)
            with patch('main.QSettings', return_value=settings):
                c = Controller(self.app)
                for mode in EXTRA_LABELS:
                    c.set_mode(mode)
                    for window in c.windows:
                        window.tick(.1)
                        self.assertFalse(window.grab().isNull(), mode)
                c.set_fps(60)
                self.assertEqual(c.timer.interval(), 17)
                c.open_customization()
                c.customization.navigation.setCurrentRow(6)
                self.assertIs(c.customization.tabs.currentWidget().studio_page, c.customization.catalog_page)
                c.customization.hide()
                c.timer.stop()
                c.calendar_timer.stop()
                c.tray.hide()
                for window in c.windows:
                    window.close()
                c.customization.deleteLater()
            p = dict(x=100, y=100, phase=0, angle=0, spin=1, speed=30)
            advance(p, 'bubbles', .2, 800, 600)
            self.assertLess(p['y'], 100)

    def test_import_export_style_without_automatic_application(self):
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'shared.json'
            settings = QSettings(str(Path(directory)/'settings.ini'), QSettings.Format.IniFormat)
            with patch('main.QSettings', return_value=settings):
                c = Controller(self.app)
                c.open_customization()
                page = c.customization.styles_page
                previous = c.mode
                with patch('style_page.QFileDialog.getSaveFileName', return_value=(str(path), '')):
                    page.export_style()
                self.assertEqual(json.loads(path.read_text())['format'], 'seasonal-style-v1')
                with patch('style_page.QFileDialog.getOpenFileName', return_value=(str(path), '')):
                    page.import_style()
                self.assertEqual(len(page.library.custom), 1)
                self.assertEqual(c.mode, previous)
                path.write_text('{"format":"seasonal-style-v1","name":"broken","style":{}}')
                with patch('style_page.QFileDialog.getOpenFileName', return_value=(str(path), '')):
                    page.import_style()
                self.assertEqual(len(page.library.custom), 1)
                c.timer.stop()
                c.calendar_timer.stop()
                c.tray.hide()
                for window in c.windows:
                    window.close()
                c.customization.hide()
                c.customization.deleteLater()

    def test_failed_clone_removes_only_its_staging_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            fake = base/'failing-git'
            fake.write_text('#!'+sys.executable+'\nimport sys\nfrom pathlib import Path\nPath(sys.argv[-1]).mkdir()\nprint("Fixture: network unavailable")\nsys.exit(1)\n')
            fake.chmod(0o755)
            settings = QSettings(str(base/'settings.ini'), QSettings.Format.IniFormat)
            messages = []
            page = CatalogPage(SimpleNamespace(c=SimpleNamespace(settings=settings), note=messages.append))
            page.root = base/'downloads'
            page.root.mkdir()
            keep = page.root/'keep.txt'
            keep.write_text('keep')
            with patch('catalog.shutil.which', return_value=str(fake)):
                page.clone()
                self.wait(lambda: page.staging is None)
            self.assertEqual(keep.read_text(), 'keep')
            self.assertFalse((page.root/'catppuccin-kde').exists())
            self.assertFalse(any(page.root.glob('.partial-*')))
            self.assertIn('не завершено', messages[-1])
            page.deleteLater()

    def test_color_scan_rejects_external_symlink_and_invalid_files(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base/'repo'
            root.mkdir()
            content = '[General]\nName=Test\n[Colors:Window]\nBackgroundNormal=30,40,50\n'
            (root/'valid.colors').write_text(content)
            (base/'outside.colors').write_text(content)
            (root/'escape.colors').symlink_to(base/'outside.colors')
            (root/'invalid.colors').write_text('not a KDE palette')
            self.assertEqual([p.name for p in find_schemes(root)], ['valid.colors'])

    def test_color_apply_and_restore_remembers_original_scheme(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            config = base/'config'
            config.mkdir()
            (config/'kdeglobals').write_text('[General]\nColorScheme=OriginalUserTheme\n')
            root = base/'repo'
            root.mkdir()
            path = root/'test.colors'
            path.write_text('[General]\nName=Test\n[Colors:Window]\nBackgroundNormal=30,40,50\n')
            fake = base/'apply-palette'
            fake.write_text('#!'+sys.executable+'\nimport sys\nfrom pathlib import Path\np=Path('+repr(str(base/'calls'))+')\nwith p.open("a") as f: f.write(sys.argv[1]+"\\n")\n')
            fake.chmod(0o755)
            settings = QSettings(str(base/'settings.ini'), QSettings.Format.IniFormat)
            manager = ColorSchemes(settings)
            real_which = shutil.which
            with patch.dict(os.environ, {'XDG_CONFIG_HOME': str(config)}), \
                 patch('color_schemes.QStandardPaths.writableLocation', return_value=str(base/'data')), \
                 patch('color_schemes.shutil.which', side_effect=lambda name: str(fake) if name == 'plasma-apply-colorscheme' else real_which(name)):
                messages = []
                manager.apply(path, root, messages.append)
                self.wait(lambda: bool(messages))
                self.assertIn('застосовано', messages[-1])
                self.assertEqual(settings.value('catalog_previous_color_scheme'), 'OriginalUserTheme')
                self.assertEqual(len(list((base/'data/color-schemes').glob('Seasonal-*.colors'))), 1)
                messages.clear()
                manager.restore(messages.append)
                self.wait(lambda: bool(messages))
                self.assertIn('повернуто', messages[-1])
                self.assertFalse(settings.contains('catalog_previous_color_scheme'))
                self.assertEqual((base/'calls').read_text().splitlines()[-1], 'OriginalUserTheme')

    def test_managed_autostart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'startup.desktop'
            with patch('preferences.autostart_path', return_value=path):
                set_autostart(True)
                self.assertTrue(autostart_enabled())
                self.assertIn('main.py', path.read_text())
                set_autostart(False)
                self.assertFalse(path.exists())
                path.write_text('foreign config')
                with self.assertRaises(ValueError):
                    set_autostart(False)
                self.assertEqual(path.read_text(), 'foreign config')


if __name__ == '__main__':
    unittest.main()
