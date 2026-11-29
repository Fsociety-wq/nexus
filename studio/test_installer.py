import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_QUICK_BACKEND'] = 'software'
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings
from install_core import (roots, tracked_paths, create_backup, restore_backup, make_plan,
                          tree_digest, write_json, available_route, recipe)
from install_worker import run_job


class InstallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def fixture(self, base):
        home = base/'user'
        r = roots(home=home, config=home/'.config', data=home/'.local/share')
        r['config'].mkdir(parents=True)
        data = json.loads(Path(__file__).with_name('github_catalog.json').read_text())['entries']
        item = next(x for x in data if x['id'] == 'catppuccin-kde')
        library = r['data']/'seasonal-overlay/github'
        source = library/item['id']
        source.mkdir(parents=True)
        (source/'install.sh').write_text('#!/bin/sh\n# fixture only\n')
        for args in [['init','-q'], ['remote','add','origin','https://github.com/catppuccin/kde.git'],
                     ['add','.'], ['-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture']]:
            subprocess.run(['git','-C',str(source),*args], check=True, capture_output=True)
        jobs = r['data']/'seasonal-overlay/installations'
        jobs.mkdir(parents=True)
        job = jobs/'test-job'
        job.mkdir()
        plan = make_plan(item, source, locations=r)
        write_json(job/'plan.json', plan)
        return r, source, library, jobs, job, plan

    def test_backup_restore_missing_files_unrelated_files_and_symlink_content(self):
        with tempfile.TemporaryDirectory() as directory:
            r, source, library, jobs, job, plan = self.fixture(Path(directory))
            existing = r['config']/'kdeglobals'
            existing.write_text('before')
            actual = r['home']/'my-kwin'
            actual.write_text('linked-before')
            link = r['config']/'kwinrc'
            link.symlink_to(actual)
            create_backup(plan, job)
            existing.write_text('after')
            link.write_text('linked-after')
            created = r['config']/'Kvantum'
            created.mkdir()
            (created/'new').write_text('installed')
            unrelated = r['home']/'notes.txt'
            unrelated.write_text('keep')
            recovery = restore_backup(plan, job)
            self.assertEqual(existing.read_text(), 'before')
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.read_text(), 'linked-before')
            self.assertFalse(created.exists())
            self.assertEqual(unrelated.read_text(), 'keep')
            self.assertTrue(Path(recovery).is_dir())

    def test_job_creates_backup_before_first_command_and_restores(self):
        with tempfile.TemporaryDirectory() as directory:
            r, source, library, jobs, job, plan = self.fixture(Path(directory))
            config = r['config']/'kdeglobals'
            config.write_text('[KDE]\nLookAndFeelPackage=Before\n')
            calls = []
            def runner(command, cwd, log):
                self.assertTrue((job/'backup.json').exists())
                calls.append(command)
                self.assertEqual(cwd, job/'source')
                self.assertEqual((cwd/'install.sh').read_text(), (source/'install.sh').read_text())
                if command[0] == 'bash':
                    config.write_text('[KDE]\nLookAndFeelPackage=Catppuccin-Mocha-Blue\n')
                return 0
            with patch('install_worker.app_paths', return_value=(r,library,jobs)), \
                 patch.dict(os.environ, {'XDG_CONFIG_HOME':str(r['config'])}):
                self.assertEqual(run_job(job, runner=runner), 0)
                self.assertEqual(json.loads((job/'state.json').read_text())['status'], 'completed')
                self.assertTrue(calls)
                self.assertEqual(run_job(job, restore=True, runner=runner), 0)
            self.assertIn('LookAndFeelPackage=Before', config.read_text())

    def test_changed_source_blocks_commands_and_no_backup_created(self):
        with tempfile.TemporaryDirectory() as directory:
            r, source, library, jobs, job, plan = self.fixture(Path(directory))
            (source/'install.sh').write_text('changed after review')
            with patch('install_worker.app_paths', return_value=(r,library,jobs)):
                result = run_job(job, runner=lambda *args: self.fail('Must not execute'))
            self.assertEqual(result, 1)
            self.assertFalse((job/'backup.json').exists())

    def test_failure_keeps_recoverable_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            r, source, library, jobs, job, plan = self.fixture(Path(directory))
            config = r['config']/'kdeglobals'
            config.write_text('original')
            def fail(command, cwd, log):
                config.write_text('partial installation')
                return 7
            with patch('install_worker.app_paths', return_value=(r,library,jobs)):
                self.assertEqual(run_job(job, runner=fail), 7)
                self.assertEqual(run_job(job, restore=True), 0)
            self.assertEqual(config.read_text(), 'original')

    def test_tampered_restore_manifest_rejected_before_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            r, source, library, jobs, job, plan = self.fixture(Path(directory))
            target = r['config']/'kdeglobals'
            target.write_text('keep')
            create_backup(plan, job)
            data = json.loads((job/'backup.json').read_text())
            data['entries'][0]['path'] = str(r['home']/'not-approved')
            write_json(job/'backup.json',data)
            with self.assertRaises(ValueError):
                restore_backup(plan, job)
            self.assertEqual(target.read_text(), 'keep')

    def test_routes_and_terminal_arguments_are_separate(self):
        from installer_page import terminal_command
        items = json.loads(Path(__file__).with_name('github_catalog.json').read_text())['entries']
        routes = {item['id']:available_route(item) for item in items}
        self.assertEqual(routes['catppuccin-kde'], 'kde-theme')
        self.assertEqual(routes['tahoe-kde'], 'kde-profile')
        self.assertEqual(routes['hyde'], 'arch')
        self.assertIsNone(routes['ml4w'])
        with patch('installer_page.shutil.which', side_effect=lambda name:'/usr/bin/konsole' if name=='konsole' else None):
            executable,args = terminal_command(['--job', '/tmp/a path;literal'])
        self.assertEqual(executable, '/usr/bin/konsole')
        self.assertIn('/tmp/a path;literal', args)
        self.assertNotIn('-c', args)

    def test_external_source_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)/'source'
            root.mkdir()
            (root/'escape').symlink_to('/etc/passwd')
            with self.assertRaises(ValueError):
                tree_digest(root)

    def test_catalog_button_opens_installer_without_applying(self):
        from main import Controller
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'test.ini'), QSettings.Format.IniFormat)
            with patch('main.QSettings', return_value=settings):
                c = Controller(self.app)
                c.open_customization()
                panel = c.customization
                panel.catalog_page.open_installer()
                self.assertIs(panel.tabs.currentWidget().studio_page, panel.installer_page)
                self.assertEqual(panel.installer_page.profile.currentData(), 'catppuccin-kde')
                self.assertIsNone(panel.installer_page.plan)
                panel.installer_page.route.setCurrentIndex(2)
                self.assertEqual(panel.installer_page.profile.count(), 3)
                self.assertIsNone(panel.installer_page.plan)
                c.timer.stop()
                c.calendar_timer.stop()
                c.tray.hide()
                for window in c.windows: window.close()
                panel.hide()
                panel.deleteLater()


if __name__ == '__main__':
    unittest.main()
