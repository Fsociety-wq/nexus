import json,os,shutil,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from test_foundation import ROOT,LaunchTests
from nothing import config,design
from nothing.glyph import CONFIG
from nothing.studio import open_studio
from nothing.install import install,uninstall
fixture=LaunchTests.fixture
del LaunchTests

class GlyphStudioTests(unittest.TestCase):
    def test_migration_bounds_and_style_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text('{"version":1}')
            before=path.read_bytes();self.assertFalse(config.read(path)['glyphEnabled']);self.assertEqual(path.read_bytes(),before)
            for key,value in [('glyphEnabled',1),('glyphStyle','command'),('glyphColor','#bad'),('glyphSize',139),('glyphSize',421),('glyphOpacity',True),('glyphOpacity',81)]:
                with self.subTest(key=key,value=value),self.assertRaises(config.ConfigError):config.validate({key:value})
            config.change('glyphEnabled',True,path);config.change('glyphStyle','matrix',path)
            result=design.apply(design.plan('preset:signal',path),path)
            self.assertTrue(result['glyphEnabled']);self.assertEqual(result['glyphStyle'],'matrix')
            self.assertNotIn('glyphEnabled',design.plan(design.export(path),path)['changes'])
    def test_studio_safe_argv_and_explicit_missing_dependencies(self):
        with tempfile.TemporaryDirectory(prefix='studio space ') as d:
            root=Path(d);(root/'studio').mkdir();(root/'studio/main.py').write_text('pass')
            with patch('nothing.studio.config.config_path',return_value=root/'profile/settings.json'),patch('nothing.studio.importlib.util.find_spec',return_value=object()),patch('nothing.studio.subprocess.Popen') as spawn:
                open_studio(root)
                args,kw=spawn.call_args
                self.assertEqual(args[0],[sys.executable,str(root/'studio/main.py'),'--studio','--hyprland'])
                self.assertEqual(kw['env']['NOTHING_SHELL_INTEGRATED_STUDIO'],'1');self.assertNotIn('shell',kw)
                self.assertEqual((root/'profile/studio.log').stat().st_mode&0o777,0o600)
            with patch('nothing.studio.importlib.util.find_spec',return_value=None),self.assertRaisesRegex(RuntimeError,'python-pyside6'):open_studio(root)
    def test_installed_customizer_without_recursive_archive(self):
        with tempfile.TemporaryDirectory() as d:
            prefix=Path(d)/'prefix';install(ROOT,prefix)
            studio=prefix/'share/nothing-shell/app/studio'
            self.assertTrue((studio/'main.py').is_file());self.assertTrue((studio/'assets/dotline').is_dir())
            self.assertFalse((studio/'assets/nothing-shell').exists())
            uninstall(prefix)
            self.assertFalse((studio/'main.py').exists())
    def test_real_qml_audio_process_and_opt_out_lifecycle(self):
        if not shutil.which('quickshell'):self.skipTest('quickshell missing')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env,_=fixture(self,root);binary=root/'bin';binary.mkdir();marker=root/'cava-pids'
            fake=binary/'cava';fake.write_text('#!'+sys.executable+'\n'+'''import os,sys,time
from pathlib import Path
text=Path(sys.argv[2]).read_text()
assert 'method = pipewire' in text and 'source = auto' in text
with open(os.environ['GLYPH_TEST_PIDS'],'a') as f:f.write(str(os.getpid())+'\\n')
while True:
 print('0;20;40;60;80;100;50;25;',flush=True)
 time.sleep(.05)
''');fake.chmod(0o755);env['PATH']=str(binary)+os.pathsep+env['PATH'];env['GLYPH_TEST_PIDS']=str(marker)
            result=subprocess.run(['quickshell','--no-color','-p',str(ROOT/'glyph-test.qml')],env=env,capture_output=True,text=True,timeout=16)
            output=result.stdout+result.stderr
            self.assertIn('GLYPH_PASS',output,output)
            for bad in ('GLYPH_FAIL','WARN scene:','ReferenceError:','Error:'):self.assertNotIn(bad,output,output)
            for pid in map(int,marker.read_text().splitlines()):
                for _ in range(50):
                    if not Path(f'/proc/{pid}').exists():break
                    time.sleep(.02)
                self.assertFalse(Path(f'/proc/{pid}').exists(),'CAVA child leaked')
    def test_missing_cava_is_actionable(self):
        env={**os.environ,'PATH':'/nonexistent'}
        result=subprocess.run([sys.executable,str(ROOT/'scripts/glyph-audio')],env=env,capture_output=True,text=True,timeout=5)
        self.assertNotEqual(result.returncode,0);self.assertIn('pacman -S cava',result.stderr)
    def test_cava_configuration_is_bounded_output_monitor(self):
        self.assertIn('framerate = 20',CONFIG);self.assertIn('bars = 8',CONFIG)
        self.assertIn('method = pipewire',CONFIG);self.assertIn('source = auto',CONFIG)
        self.assertNotIn('microphone',CONFIG);self.assertIn('raw_target = /dev/stdout',CONFIG)

    def test_shipped_studio_opens_offscreen_with_integrated_page(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);env,_=fixture(self,root)
            env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'settings'),NOTHING_SHELL_INTEGRATED_STUDIO='1')
            result=subprocess.run([sys.executable,str(ROOT/'studio/main.py'),'--hyprland','--studio','--smoke-test'],env=env,capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertNotIn('Traceback',result.stderr)
    def test_real_cava_fft_on_synthetic_pcm_without_audio_device(self):
        import math,struct,select,threading
        cava=shutil.which('cava')
        if not cava:self.skipTest('optional CAVA missing')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);fifo=root/'pcm';os.mkfifo(fifo)
            conf=root/'config';conf.write_text(CONFIG.replace('method = pipewire\nsource = auto',f'method = fifo\nsource = {fifo}\nsample_rate = 44100\nsample_bits = 16'))
            process=subprocess.Popen([cava,'-p',str(conf)],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            stopped=threading.Event()
            tone=b''.join(struct.pack('<hh',int(math.sin(i*2*math.pi*1000/44100)*12000),int(math.sin(i*2*math.pi*1000/44100)*12000)) for i in range(44100))
            def feed():
                fd=None
                try:
                    while not stopped.is_set():
                        try:fd=os.open(fifo,os.O_WRONLY|os.O_NONBLOCK);break
                        except OSError:stopped.wait(.02)
                    index=0
                    while not stopped.is_set() and fd is not None:
                        try:
                            count=os.write(fd,tone[index:index+4096]);index=(index+count)%len(tone)
                        except BlockingIOError:stopped.wait(.01)
                        except BrokenPipeError:break
                finally:
                    if fd is not None:os.close(fd)
            writer=threading.Thread(target=feed);writer.start()
            received=b'';valid=False;deadline=time.monotonic()+5
            try:
                while time.monotonic()<deadline and process.poll() is None:
                    if select.select([process.stdout],[],[],.1)[0]:
                        received+=os.read(process.stdout.fileno(),4096)
                        while b'\n' in received:
                            line,received=received.split(b'\n',1)
                            fields=line.rstrip(b';').split(b';')
                            if len(fields)==8 and all(v.isdigit() for v in fields) and any(int(v)>0 for v in fields):valid=True;break
                        if valid:break
            finally:
                stopped.set();process.terminate()
                try:out,err=process.communicate(timeout=3)
                except subprocess.TimeoutExpired:process.kill();out,err=process.communicate()
                writer.join(timeout=2)
            self.assertFalse(writer.is_alive());self.assertTrue(valid,err.decode(errors='replace'))
