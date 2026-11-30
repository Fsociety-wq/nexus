"""Dot artwork coverage, renderer compatibility and persisted style round trips."""
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from nothing import config, design

ROOT=Path(__file__).resolve().parents[1]
class DotIconTests(unittest.TestCase):
    def test_complete_static_artwork_in_both_themes(self):
        ns='{http://www.w3.org/2000/svg}'
        originals={p.name.removesuffix('-dark.svg') for p in (ROOT/'assets/icons').glob('*-dark.svg') if '-dots-' not in p.name}
        for name in originals|{'clock'}:
            for tone in ('dark','light'):
                path=ROOT/f'assets/icons/{name}-dots-{tone}.svg'
                root=ET.parse(path).getroot()
                self.assertEqual(root.attrib['viewBox'],'0 0 24 24')
                self.assertGreater(len(root),10)
                self.assertTrue(all(c.tag==ns+'circle' for c in root))
                points={(c.attrib['cx'],c.attrib['cy']) for c in root}
                self.assertEqual(len(points),len(root))
                for c in root:
                    self.assertTrue(1 <= float(c.attrib['cx']) <= 23)
                    self.assertTrue(1 <= float(c.attrib['cy']) <= 23)
    def test_style_round_trip_and_old_preferences(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            for mode in ('symbolic','original','dots'):
                config.change('iconStyle',mode,path)
                self.assertEqual(config.read(path)['iconStyle'],mode)
                self.assertEqual(design.plan(design.export(path),path)['changes']['iconStyle'],mode)
            for phrase in ('крапкові іконки','іконки з крапок','dotted icons'):
                self.assertEqual(design.plan(phrase,path)['changes']['iconStyle'],'dots')
    def test_qt_svg_renderer(self):
        from PySide6.QtSvg import QSvgRenderer
        from PySide6.QtGui import QImage,QPainter
        for path in (ROOT/'assets/icons').glob('*-dots-*.svg'):
            renderer=QSvgRenderer(str(path));self.assertTrue(renderer.isValid(),path.name)
            image=QImage(48,48,QImage.Format.Format_ARGB32);image.fill(0)
            painter=QPainter(image);renderer.render(painter);painter.end()
            self.assertTrue(any(image.pixelColor(x,y).alpha()>0 for x in range(48) for y in range(48)),path.name)
