"""Verified first-release bundling and studio entry; no native session or admin action is run."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import hashlib,io,json,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QMessageBox
from nothing_shell_bundle import unpack

class NothingShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def fixture(self,root,bad=False):
        assets=root/'assets';assets.mkdir();archive=assets/'nothing-shell-fixture.tar.gz'
        with tarfile.open(archive,'w:gz') as tar:
            for name,body in [('nothing-shell-fixture/VERSION',b'0.1.0-preview.1'),('nothing-shell-fixture/scripts/nothing-start',b'print("fixture")')]+([('nothing-shell-fixture/../../escape',b'bad')] if bad else []):
                item=tarfile.TarInfo(name);item.size=len(body);item.mode=0o755;tar.addfile(item,io.BytesIO(body))
        (assets/'release.json').write_text(json.dumps({'version':'0.1.0-preview.1','archive':archive.name,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}))
        return assets
    def test_unpack_idempotence_tamper_detection_and_checksum(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);assets=self.fixture(root);target,data=unpack(root/'state',assets)
            self.assertEqual(unpack(root/'state',assets)[0],target)
            (target/'scripts/nothing-start').write_text('edited')
            # Tampering with the local marker cannot bless an edited source file.
            (target/'complete.json').write_text('{"files":{}}')
            with self.assertRaises(ValueError):unpack(root/'state',assets)
            (assets/data['archive']).write_bytes(b'bad')
            with self.assertRaises(ValueError):unpack(root/'state',assets)
    def test_traversal_rejected_without_writing_outside(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);assets=self.fixture(root,bad=True)
            with self.assertRaises(ValueError):unpack(root/'state',assets)
            self.assertFalse((root/'escape').exists())
    def test_studio_has_lazy_shell_page_and_no_automatic_launch(self):
        from main import Controller
        from PySide6.QtCore import QSettings
        with tempfile.TemporaryDirectory() as d:
            settings=QSettings(d+'/settings.ini',QSettings.Format.IniFormat)
            with patch('main.QSettings',return_value=settings):c=Controller(self.app)
            c.open_customization();panel=c.customization
            self.assertEqual(len(panel.home_page.actions),3)
            self.assertEqual(panel.tabs.tabText(16),'Nothing Shell')
            self.assertFalse(panel._lazy_areas['nothing_shell_page'].ready)
            panel.open_section(16);page=panel.nothing_shell_page
            self.assertIsNone(page.process);self.assertIsNone(page.test_process)
            with patch.object(page,'run') as run,patch.object(page,'source',return_value=Path(d)):
                page.install_shell();self.assertEqual(run.call_args.args[0],['python3',str(Path(d)/'scripts/install-local')])
            c.timer.stop();c.calendar_timer.stop();c.tray.hide()
            for w in c.windows:w.close()
            panel.hide();panel.deleteLater()
    def test_registration_requires_confirmation_and_exact_installed_record(self):
        from nothing_shell_page import NothingShellPage
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);staged=root/'.local/share/wayland-sessions/nothing-shell.desktop';staged.parent.mkdir(parents=True)
            staged.write_text('[Desktop Entry]\nName=Nothing Shell\nExec=/test\n')
            manifest=root/'.local/share/nothing-shell/installation.json';manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({'files':{'share/wayland-sessions/nothing-shell.desktop':hashlib.sha256(staged.read_bytes()).hexdigest()}}))
            page=NothingShellPage(None)
            with patch('nothing_shell_page.SYSTEM_ENTRY',root/'system-entry.desktop'),patch('nothing_shell_page.Path.home',return_value=root),patch('nothing_shell_page.shutil.which',side_effect=lambda name:'/usr/bin/'+name),patch('nothing_shell_page.QMessageBox.question',return_value=QMessageBox.StandardButton.No) as question,patch.object(page,'run') as run:
                page.register_session();question.assert_called_once();run.assert_not_called()
            page.deleteLater()
    def test_known_old_registration_can_be_repaired_only_after_confirmation(self):
        from nothing_shell_page import NothingShellPage
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);command=str(root/'.local/bin/nothing-session')
            staged=root/'.local/share/wayland-sessions/nothing-shell.desktop';staged.parent.mkdir(parents=True)
            staged.write_text('[Desktop Entry]\nName=Nothing Shell\nExec='+command+'\n')
            target=root/'system-entry.desktop';target.write_text(staged.read_text().replace('Exec='+command,'Exec="'+command+'"'))
            manifest=root/'.local/share/nothing-shell/installation.json';manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({'files':{'share/wayland-sessions/nothing-shell.desktop':hashlib.sha256(staged.read_bytes()).hexdigest()}}))
            page=NothingShellPage(None)
            with patch('nothing_shell_page.SYSTEM_ENTRY',target),patch('nothing_shell_page.Path.home',return_value=root),patch('nothing_shell_page.shutil.which',side_effect=lambda name:'/usr/bin/'+name),patch('nothing_shell_page.QMessageBox.question',return_value=QMessageBox.StandardButton.No) as question,patch.object(page,'run') as run:
                page.register_session();question.assert_called_once();run.assert_not_called()
                question.reset_mock();question.return_value=QMessageBox.StandardButton.Yes
                page.register_session();run.assert_called_once()
                self.assertEqual(run.call_args.args[0][-2:],[str(staged),str(target)])
                run.reset_mock();question.reset_mock();target.write_text('[Desktop Entry]\nExec=/unrelated-session\n')
                page.register_session();question.assert_not_called();run.assert_not_called()
            page.deleteLater()
