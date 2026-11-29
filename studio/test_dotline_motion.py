"""Native assets and reversible motion settings, isolated from the live desktop."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import json,subprocess,tempfile,unittest,shutil
from pathlib import Path
from unittest.mock import patch
from PySide6.QtGui import QImage,QPainter
from PySide6.QtSvg import QSvgRenderer
from dotline_theme import ASSETS,install
from dotline_motion import apply_motion,MOTION_ID
from test_appearance import AppearanceTests as _AppearanceTests

class DotlineMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])
    wait=_AppearanceTests.wait
    backend=_AppearanceTests.backend

    def test_motion_reapply_and_restore_original_loaded_state_and_config(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'XDG_CONFIG_HOME':directory}):
            root=Path(directory);(root/'kwinrc').write_text('[Desktops]\nNumber=4\n[Effect-seasonal-dotline-motion]\nDuration=333\n')
            b=self.backend(root)
            for preset in ('soft','quick','quiet'):
                ok,msg=self.wait(lambda cb:apply_motion(b,preset,cb));self.assertTrue(ok,msg)
                self.assertEqual(set(json.loads((root/'effects.json').read_text())),{'blur',MOTION_ID})
            self.assertEqual(b.read_backup('dotline_motion')['loaded'],['fade'])
            self.assertIn('Distance=0',(root/'kwinrc').read_text())
            self.assertTrue(self.wait(lambda cb:b.restore('dotline_motion',cb))[0])
            self.assertEqual(set(json.loads((root/'effects.json').read_text())),{'blur','fade'})
            text=(root/'kwinrc').read_text();self.assertIn('Duration=333',text);self.assertIn('Number=4',text)
            self.assertNotIn('Distance=',text);self.assertNotIn('Enabled=',text)
            self.assertFalse(b.backup_file('dotline_motion').exists())

    def test_white_icons_have_transparency_and_original_shapes(self):
        icons=list((ASSETS/'icons/seasonal-dotline/scalable').rglob('*.svg'))
        self.assertGreater(len(icons),95)
        for path in icons:
            renderer=QSvgRenderer(str(path));self.assertTrue(renderer.isValid(),str(path))
            image=QImage(64,64,QImage.Format.Format_ARGB32_Premultiplied);image.fill(0)
            p=QPainter(image);renderer.render(p);p.end()
            self.assertEqual(image.pixelColor(0,0).alpha(),0)
            colors=[image.pixelColor(x,y) for y in range(64) for x in range(64) if image.pixelColor(x,y).alpha()>100]
            self.assertTrue(colors,path.name)
            self.assertTrue(all(c.red()>240 and c.green()>240 and c.blue()>240 for c in colors),path.name)
        image=QImage(str(ASSETS/'wallpapers/local.seasonal.dotline/contents/images/3840x2160.png'))
        self.assertEqual((image.width(),image.height()),(3840,2160))

    def test_motion_package_and_install(self):
        with tempfile.TemporaryDirectory() as directory:
            root=install(Path(directory)/'data');source=ASSETS/'kwin/effects'/MOTION_ID
            self.assertTrue((root/'kwin/effects'/MOTION_ID/'contents/code/main.js').is_file())
            import xml.etree.ElementTree as ET
            schema=ET.parse(source/'contents/config/main.xml')
            self.assertEqual(schema.find('{http://www.kde.org/standards/kcfg/1.0}group').get('name'),'')
            tool=shutil.which('kpackagetool6')
            if tool:
                result=subprocess.run([tool,'--type','KWin/Effect','--packageroot',str(Path(directory)/'packages'),'--install',str(source)],capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,0,result.stderr+result.stdout)

    def test_effect_runtime_events_exclusions_and_reduced_motion(self):
        source=ASSETS/'kwin/effects'/MOTION_ID/'contents/code/main.js'
        program=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
function signal(){return {connect(fn){this.fn=fn}}}
const calls=[],cancelled=[];
const Effect={Opacity:1,Scale:2,Translation:3,WindowAddedGrabRole:4,WindowClosedGrabRole:5};
const effects={hasActiveFullScreenEffect:false,windowAdded:signal(),windowClosed:signal(),windowDataChanged:signal()};
const config={Duration:100,Distance:0,Scale:1};
const effect={configChanged:signal(),animationEnded:signal(),readConfig(k,d){return config[k]??d},isGrabbed(w,r){return !!w.grabbed}};
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),{Effect,effects,effect,QEasingCurve:{InCubic:1,OutCubic:2},animationTime:n=>n,animate(x){calls.push(x);return [1,2,3]},cancel:x=>cancelled.push(x)});
const w={visible:true,managed:true,normalWindow:true};
effects.windowAdded.fn(w);assert.equal(calls.length,1);
assert.equal(calls[0].animations[1].from,1);assert.equal(calls[0].animations[2].from.value2,0);
effects.windowClosed.fn(w);assert.equal(calls.length,2);assert.equal(cancelled.length,1);
for(const flag of ['lockScreen','outline','popupWindow','desktopWindow','dock','fullScreen','grabbed'])effects.windowAdded.fn({...w,[flag]:true});
effects.windowAdded.fn({...w,windowClass:'ksmserver ksmserver'});
assert.equal(calls.length,2);
effects.hasActiveFullScreenEffect=true;effects.windowAdded.fn(w);assert.equal(calls.length,2);
effects.hasActiveFullScreenEffect=false;
for(const id of [1,2,3])effect.animationEnded.fn(w,id);
assert.equal(w.dotlineAnimation,undefined);
config.Distance=16;config.Scale=.97;effect.configChanged.fn();effects.windowAdded.fn({...w,dialog:true});
assert.equal(calls.length,3);assert(calls[2].animations[2].from.value2>0);
'''
        result=subprocess.run(['node','-e',program,str(source)],capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)

# Avoid collecting the imported helper TestCase a second time.
del _AppearanceTests
