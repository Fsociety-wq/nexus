import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_QUICK_BACKEND'] = 'software'
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from PySide6.QtCore import QObject, Signal, QByteArray, QSettings
from PySide6.QtGui import QImage, QColor, QPixmap
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtWidgets import QApplication
from catalog import CatalogPage, load_catalog
from catalog_preview import ScreenshotStore, ASSETS


class FakeReply(QObject):
    finished = Signal()
    downloadProgress = Signal(int, int)
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.cancelled = False
    def error(self):
        return QNetworkReply.NetworkError.OperationCanceledError if self.cancelled else QNetworkReply.NetworkError.NoError
    def readAll(self):
        return QByteArray(self.data)
    def abort(self):
        self.cancelled = True
        self.finished.emit()


class FakeNetwork:
    def __init__(self, data):
        self.reply = FakeReply(data)
        self.calls = 0
    def get(self, request):
        self.calls += 1
        return self.reply


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_bundled_author_screenshots_load_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ScreenshotStore(cache_root=directory)
            bundled_configs = 0
            for item in load_catalog()['entries']:
                has_local = False
                self.assertTrue(item['screenshots'])
                for shot in item['screenshots']:
                    if shot.get('local'):
                        has_local = True
                        self.assertTrue((ASSETS/shot['local']).is_file())
                        self.assertFalse(store.lookup(shot).isNull(), shot['local'])
                bundled_configs += int(has_local)
            self.assertEqual(bundled_configs, 7)
            self.assertFalse(store.requests)

    def test_network_result_cached_and_reused_offline(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'fixture.png'
            image = QImage(120, 80, QImage.Format.Format_ARGB32)
            image.fill(QColor('#336699'))
            image.save(str(path))
            store = ScreenshotStore(cache_root=Path(directory)/'cache')
            network = FakeNetwork(path.read_bytes())
            store.network = network
            shot = {'name':'fixture', 'url':'https://example.invalid/screen.png', 'local':''}
            loaded = []
            store.loaded.connect(lambda key, pix: loaded.append((key,pix)))
            store.request(shot)
            store.request(shot)
            self.assertEqual(network.calls, 1)
            network.reply.finished.emit()
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0][1].width(), 120)
            self.assertTrue((store.cache/(store.key(shot)+'.image')).is_file())
            offline = ScreenshotStore(cache_root=store.cache)
            self.assertFalse(offline.lookup(shot).isNull())
            self.assertFalse(offline.requests)
            self.assertTrue(store.decode(b'not an image').isNull())

    def test_large_download_rejected_and_no_cache_written(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ScreenshotStore(cache_root=directory)
            network = FakeNetwork(b'invalid')
            store.network = network
            errors = []
            store.failed.connect(lambda key, message: errors.append(message))
            store.request({'name':'bad', 'url':'https://example.invalid/huge.png'})
            network.reply.downloadProgress.emit(13_000_000, 13_000_000)
            self.assertTrue(errors)
            self.assertFalse(list(Path(directory).iterdir()))
            self.assertFalse(store.requests)

    def test_gallery_variants_zoom_and_stale_results(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = QSettings(str(Path(directory)/'settings.ini'), QSettings.Format.IniFormat)
            page = CatalogPage(SimpleNamespace(c=SimpleNamespace(settings=settings), note=lambda _: None))
            self.assertFalse(page.current_pixmap.isNull())
            first = page.current_shot_key
            page.show_shot(1)
            self.assertNotEqual(page.current_shot_key, first)
            self.assertIn('2 / 2', page.shot_label.text())
            original = page.current_pixmap.size()
            other = QPixmap(3, 3)
            page.screenshot_loaded('stale-result', other)
            self.assertEqual(page.current_pixmap.size(), original)
            page.open_large_preview()
            self.app.processEvents()
            self.assertEqual(page.viewer.image.size(), original)
            page.viewer.zoom(1.)
            self.assertEqual(page.viewer.label.size(), original)
            page.viewer.zoom(None)
            self.assertLessEqual(page.viewer.label.width(), page.viewer.area.viewport().width())
            page.viewer.close()
            page.shutdown()
            page.deleteLater()

    def test_corrupt_cache_falls_back_to_bundled_screenshot(self):
        with tempfile.TemporaryDirectory() as directory:
            shot = load_catalog()['entries'][0]['screenshots'][0]
            store = ScreenshotStore(cache_root=directory)
            corrupt = store.cache/(store.key(shot)+'.image')
            corrupt.write_bytes(b'broken')
            self.assertFalse(store.lookup(shot).isNull())
            self.assertFalse(corrupt.exists())


if __name__ == '__main__':
    unittest.main()
