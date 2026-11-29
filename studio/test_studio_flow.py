"""User flows without installing packages or changing the real desktop."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['QT_QUICK_BACKEND']='software'
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,Mock
from PySide6.QtCore import QSettings,QProcess
from PySide6.QtWidgets import QApplication
from studio_favorites import read,toggle
from styles import BUILTINS,capture,validate


class StudioFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        from main import Controller
        self.temp=tempfile.TemporaryDirectory()
        self.settings=QSettings(str(Path(self.temp.name)/'settings.ini'),QSettings.Format.IniFormat)
        with patch('main.QSettings',return_value=self.settings):self.c=Controller(self.app)
        self.c.open_customization();self.panel=self.c.customization
        self.panel.catalog_page.screenshots.request=lambda *a,**k:None

    def tearDown(self):
        self.c.timer.stop();self.c.calendar_timer.stop();self.c.tray.hide()
        for window in self.c.windows:window.close()
        self.panel.installer_page.poller.stop();self.panel.close();self.panel.deleteLater()
        self.app.processEvents();self.temp.cleanup()

    def test_cards_favorites_random_preview_and_apply_undo(self):
        page=self.panel.styles_page
        before=capture(self.c)
        page.show_all.setChecked(True)
        page.choose_card('Океан');self.assertEqual(capture(self.c),before)
        page.cards['Океан'].click();self.assertTrue(page.cards['Океан'].isChecked())
        page.favorite_style();page.only_favorites.setChecked(True)
        self.assertEqual(set(page.cards),{'Океан'})
        self.assertEqual(read(self.settings,'styles'),{'Океан'})
        page.only_favorites.setChecked(False);page.surprise()
        self.assertNotEqual(page.selector.currentText(),'Океан');self.assertEqual(capture(self.c),before)
        page.use_style();self.assertNotEqual(capture(self.c),before)
        page.undo();self.assertEqual(capture(self.c),before)
        for name in ['Лавандовий вечір','М’ятний спокій','Тихий космос']:validate(BUILTINS[name])

    def test_navigation_search_shortcut_and_catalog_favorites(self):
        panel=self.panel
        panel.nav_search.setText('іконки')
        self.assertTrue(panel.navigation.item(0).isHidden())
        self.assertFalse(panel.navigation.item(9).isHidden())
        panel.styles_page.shortcut('theme_library_page')
        self.assertEqual(panel.nav_search.text(),'')
        self.assertIs(panel.tabs.currentWidget().studio_page,panel.theme_library_page)
        catalog=panel.catalog_page;project=catalog.selected()['id']
        catalog.favorite_project();catalog.only_favorites.setChecked(True)
        self.assertEqual([e['id'] for e in catalog.visible_items],[project])
        catalog.favorite_project();self.assertEqual(catalog.visible_items,[])
        self.settings.setValue('favorites/catalog','invalid JSON')
        self.assertEqual(read(self.settings,'catalog'),set())

    def test_installer_summary_and_primary_dependency_action(self):
        page=self.panel.installer_page
        self.assertTrue(page.details.isHidden())
        page.technical.setChecked(True);self.assertFalse(page.details.isHidden())
        page.technical.setChecked(False)
        page.pending=(page.profile.currentData(),page.variant.currentData(),page.packages.isChecked())
        plan=dict(name='Test icons',project=page.profile.currentData(),route='icon-pack',variant='dark',revision='123',
            backup_bytes=1024*1024,source_bytes=100,commands=[['make','install']],backup_paths=['/tmp/test-icons'],missing=['make'])
        inspector=Mock()
        inspector.readAllStandardOutput.return_value=json.dumps(plan).encode();inspector.readAllStandardError.return_value=b''
        with patch.object(page,'inspector',inspector),patch('installer_page.shutil.which',return_value='/usr/bin/pacman'):
            page.inspected(0,QProcess.ExitStatus.NormalExit)
        self.assertTrue(page.apply.isEnabled());self.assertIn('компоненти',page.apply.text())
        self.assertIn('1.0 МБ',page.summary.text())
        with patch.object(page,'launch') as launch:
            page.continue_install()
            launch.assert_called_once_with(['--dependencies',json.dumps(['make'])])
        self.assertFalse(page.apply.isEnabled())
        self.assertIn('Перевірити після',page.prepare_button.text())

    def test_automatic_download_clears_catalog_filters_for_requested_project(self):
        page=self.panel.installer_page;catalog=self.panel.catalog_page
        self.assertTrue(page.choose('papirus-icons'))
        catalog.only_favorites.setChecked(True);catalog.category.setCurrentIndex(1);catalog.search.setText('unrelated')
        with patch.object(page,'root',Path(self.temp.name)/'repos'),patch.object(catalog,'clone') as clone:
            page.prepare()
            clone.assert_called_once()
            self.assertEqual(catalog.selected()['id'],'papirus-icons')
            self.assertFalse(catalog.only_favorites.isChecked());self.assertEqual(catalog.category.currentIndex(),0)
        self.assertIsNone(page.waiting_download)

if __name__=='__main__':unittest.main()
