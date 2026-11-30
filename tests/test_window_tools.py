import os,shutil,subprocess,tempfile,unittest
from pathlib import Path
from test_foundation import ROOT,LaunchTests
fixture=LaunchTests.fixture
del LaunchTests

class WindowToolTests(unittest.TestCase):
    def test_transient_window_queries_and_scope(self):
        node=shutil.which('node')
        if not node:self.skipTest('node unavailable')
        code=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[1],'utf8').replace(/^\.pragma library\s*/,''),ctx);
const editor={title:'Editor <document>',activated:true,workspace:{id:1},wayland:{appId:'org.kde.kate'}};
const browser={title:'Firefox Docs',workspace:{id:3},wayland:{appId:'firefox'}};
const windows=[null,{title:'not ready',wayland:null},browser,editor];
assert.equal(ctx.results(windows,'',false,1).length,2);
assert.equal(ctx.results(windows,'DOCS FIREFOX',false,1)[0],browser);
assert.equal(ctx.results(windows,'@3 firefox',true,1)[0],browser);
assert.equal(ctx.results(windows,'',true,1)[0],editor);
assert.equal(ctx.results(windows,'$(not executed)',false,1).length,0);
assert.equal(ctx.parse('@999 kitty').workspace,999);
assert.equal(ctx.parse('@0 kitty').workspace,null);
assert.equal(windows[2],browser,'search must not reorder original model');
console.log('WINDOW_MODEL_PASS');
'''
        result=subprocess.run([node,'-e',code,str(ROOT/'services/WindowSearch.js')],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('WINDOW_MODEL_PASS',result.stdout)
    def test_real_window_picker_and_searchable_shortcut_guide(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as directory:
            env,_=fixture(self,Path(directory))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'window-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=result.stdout+result.stderr
            self.assertIn('WINDOW_TOOLS_PASS',output,output)
            for failure in ('WINDOW_TOOLS_FAIL','WARN scene:','ReferenceError:'):self.assertNotIn(failure,output,output)
