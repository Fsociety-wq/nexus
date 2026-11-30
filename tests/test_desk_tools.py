import json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_foundation import ROOT,LaunchTests
from nothing import notes,config,design
fixture=LaunchTests.fixture
del LaunchTests

class DeskToolsTests(unittest.TestCase):
    def test_notes_save_previous_revision_and_conflict(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json'
            initial=notes.read(path);self.assertEqual(initial['revision'],'missing');self.assertFalse(path.exists())
            first=notes.write('Мої нотатки\n$(never run) <text>',initial['revision'],path)
            second=notes.write('Друга версія',first['revision'],path)
            with self.assertRaises(ValueError):notes.write('stale',first['revision'],path)
            self.assertEqual(notes.read(path)['text'],'Друга версія')
            restored=notes.restore(second['revision'],path);self.assertEqual(restored['text'],first['text'])
            self.assertEqual(json.loads((path.parent/'notes.before-restore.json').read_text())['text'],'Друга версія')
            self.assertEqual((path.parent/'notes.json').stat().st_mode & 0o777,0o600)
            self.assertFalse(path.exists(),'notes must not create appearance settings')
            self.assertNotIn('never run',design.export(path))
    def test_notes_size_corrupt_data_and_symlink_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json';file=path.parent/'notes.json'
            with self.assertRaises(ValueError):notes.write('x'*(notes.LIMIT+1),'missing',path)
            with self.assertRaises(ValueError):notes.write('😀'*(notes.LIMIT//2+1),'missing',path)
            file.write_text('{broken');before=file.read_bytes()
            with self.assertRaises(ValueError):notes.write('safe','missing',path)
            self.assertEqual(file.read_bytes(),before)
            file.unlink();other=path.parent/'original.json';other.write_text('{"version":1,"text":"original"}');file.symlink_to(other)
            with self.assertRaises(ValueError):notes.read(path)
            self.assertEqual(json.loads(other.read_text())['text'],'original')
    def test_failed_notes_write_keeps_current_and_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'settings.json';current=notes.write('keep','missing',path)
            write=config.atomic_write
            def fail_current(file,data):
                if file.name=='notes.json':raise OSError('full disk')
                write(file,data)
            with patch('nothing.notes.config.atomic_write',side_effect=fail_current):
                with self.assertRaises(OSError):notes.write('new',current['revision'],path)
            self.assertEqual(notes.read(path)['text'],'keep')
            self.assertEqual(json.loads((path.parent/'notes.previous.json').read_text())['text'],'keep')
    def test_calendar_math_across_leap_year_month_edges_and_dst(self):
        node=shutil.which('node')
        if not node:self.skipTest('node unavailable')
        script=r'''
const fs=require('fs'), vm=require('vm'), assert=require('assert');
const code=fs.readFileSync(process.argv[1],'utf8').replace(/^\.pragma library\s*/,'');
const ctx={};vm.createContext(ctx);vm.runInContext(code,ctx);
assert.equal(ctx.cells(2024,1).filter(cell=>cell.inMonth).length,29);
assert.equal(ctx.cells(2023,1).filter(cell=>cell.inMonth).length,28);
for(let month=0;month<12;month++) {
 const cells=ctx.cells(2026,month);assert.equal(cells.length,42);
 assert.equal(cells[0].date.getDay(),1);assert.equal(new Set(cells.map(cell=>cell.key)).size,42);
}
assert.equal(ctx.key(ctx.shifted(new Date(2024,11,31,12),1)),'2025-01-01');
for(const day of [new Date(2024,2,9,12),new Date(2024,9,26,12)]) {
 const next=ctx.shifted(day,1);assert.equal(next.getHours(),12);
 assert.equal(ctx.key(ctx.shifted(next,-1)),ctx.key(day));
}
assert.equal(ctx.cells(1899,0).length,0);assert.equal(ctx.cells(2026,12).length,0);
console.log('CALENDAR_PASS');
'''
        for zone in ('Europe/Kyiv','America/New_York'):
            result=subprocess.run([node,'-e',script,str(ROOT/'services/CalendarModel.js')],env={**os.environ,'TZ':zone},capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('CALENDAR_PASS',result.stdout)
    def test_real_calendar_and_notes_draft_lifecycle(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell unavailable')
        with tempfile.TemporaryDirectory() as directory:
            env,_=fixture(self,Path(directory))
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'desk-test.qml')],env=env,capture_output=True,text=True,timeout=15)
            output=result.stdout+result.stderr
            self.assertIn('DESK_TOOLS_PASS',output,output)
            for fail in ('DESK_TOOLS_FAIL','WARN scene:','ReferenceError:'):self.assertNotIn(fail,output,output)
