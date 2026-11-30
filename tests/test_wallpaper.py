import json,os,struct,subprocess,tempfile,unittest,zlib
from pathlib import Path
from unittest.mock import patch
from test_foundation import ROOT,LaunchTests
from nothing import config,design,wallpaper
fixture=LaunchTests.fixture
del LaunchTests


def png(width=8,height=6,colour=b'\x22\x77\xbb'):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+colour*8)*6))+chunk(b'IEND',b'')

class WallpaperTests(unittest.TestCase):
    def test_import_is_private_immutable_copy_and_preserved_by_styles(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'profile/settings.json';image=root/'image $(never-run) #1.png';original=png();image.write_bytes(original)
            result,size=wallpaper.import_image(image.as_uri(),path)
            self.assertEqual(size,{'width':8,'height':6})
            target=path.parent/'wallpapers'/result['wallpaper']
            self.assertEqual(target.read_bytes(),original);self.assertEqual(target.stat().st_mode & 0o777,0o600)
            self.assertEqual(image.read_bytes(),original)
            self.assertTrue(wallpaper.url(result,path).startswith('file:'))
            styled=design.apply(design.plan('preset:paper',path),path)
            self.assertEqual(styled['wallpaper'],result['wallpaper'])
            self.assertNotIn(result['wallpaper'],str(design.plan(design.export(path),path)['changes']))
            image.unlink();self.assertTrue(target.exists())
            self.assertEqual(wallpaper.import_image(target.as_uri(),path)[0]['wallpaper'],result['wallpaper'])
    def test_bad_images_urls_dimensions_and_config_are_rejected(self):
        for raw in (b'<svg/>',png()[:-4],png()[:20]+b'bad'+png()[23:],png(0,1),png(20000,1),png(9000,9000)):
            with self.subTest(raw=raw[:20]),self.assertRaises(ValueError):wallpaper.dimensions(raw)
        for value in ('https://example.com/a.png','file://remote/a.png','file:///tmp/a.png?remote=1','relative.png'):
            with self.assertRaises(ValueError):wallpaper.source_path(value)
        for values in ({'wallpaper':'../../other'},{'wallpaperDim':True},{'wallpaperDim':81},{'wallpaperFit':'unknown'}):
            with self.assertRaises(ValueError):config.validate(values)
    def test_real_jpeg_header(self):
        try:from PySide6.QtGui import QImage,QColor
        except ImportError:self.skipTest('PySide6 unavailable for JPEG test fixture')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'photo.jpg';image=QImage(23,17,QImage.Format.Format_RGB32);image.fill(QColor('#778899'));self.assertTrue(image.save(str(path)))
            self.assertEqual(wallpaper.dimensions(path.read_bytes()),(23,17,'jpg'))
    def test_cache_limits_cleanup_and_symlink_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'profile/settings.json';first=root/'one.png';second=root/'two.png';first.write_bytes(png());second.write_bytes(png(colour=b'\xaa\x88\x55'))
            old,_=wallpaper.import_image(str(first),path)
            with patch('nothing.wallpaper.CACHE_LIMIT',1):
                with self.assertRaises(ValueError):wallpaper.import_image(str(second),path)
            current,_=wallpaper.import_image(str(second),path)
            unrelated=path.parent/'wallpapers/user-note.txt';unrelated.write_text('keep')
            count,kept=wallpaper.cleanup(path)
            self.assertEqual(count,1);self.assertEqual(kept,current);self.assertTrue(unrelated.exists())
            self.assertTrue(first.exists());self.assertTrue(second.exists())
            self.assertFalse((path.parent/'wallpapers'/old['wallpaper']).exists())
            active=path.parent/'wallpapers'/current['wallpaper'];active.unlink();active.symlink_to(first)
            self.assertEqual(wallpaper.url(current,path),'')
            with self.assertRaises(ValueError):wallpaper.import_image(str(second),path)
    def test_size_and_write_failures_preserve_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'profile/settings.json';image=root/'sample.png';image.write_bytes(png())
            config.change('theme','light',path);before=path.read_bytes()
            with patch('nothing.wallpaper.MAX_BYTES',5):
                with self.assertRaises(ValueError):wallpaper.import_image(str(image),path)
            with patch('nothing.wallpaper.config.atomic_write',side_effect=OSError('full disk')):
                with self.assertRaises(OSError):wallpaper.import_image(str(image),path)
            self.assertEqual(path.read_bytes(),before)
    def test_wallpaper_page_and_desktop_render_in_real_qml(self):
        import shutil
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);env,_=fixture(self,root)
            image=root/'wallpaper $(never-executed).png';image.write_bytes(png());env['NOTHING_SHELL_TEST_WALLPAPER']=image.as_uri()
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'wallpaper-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=result.stdout+result.stderr
            self.assertIn('WALLPAPER_PASS',output,output)
            self.assertNotIn('WALLPAPER_FAIL',output,output);self.assertNotIn('WARN scene:',output,output)
