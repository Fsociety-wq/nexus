"""Private, fixed CAVA configuration: monitor system output, never the microphone."""
import ctypes,os,shutil,signal,subprocess,tempfile
from pathlib import Path

CONFIG='''[general]
framerate = 20
bars = 8
autosens = 1
sleep_timer = 0
[input]
method = pipewire
source = auto
[output]
method = raw
raw_target = /dev/stdout
data_format = ascii
ascii_max_range = 100
bar_delimiter = 59
frame_delimiter = 10
channels = mono
'''

def parent_guard():
    parent=os.getppid()
    if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGTERM,0,0,0)!=0:raise OSError('Cannot guard audio process lifetime.')
    if parent==1 or os.getppid()!=parent:raise SystemExit(0)

def run():
    executable=shutil.which('cava')
    if not executable:raise RuntimeError('Для світла під музику встанови cava: sudo pacman -S cava')
    parent_guard()
    def stop(*_):raise SystemExit(0)
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    with tempfile.TemporaryDirectory(prefix='nothing-glyph-') as directory:
        path=Path(directory)/'cava.conf';path.write_text(CONFIG);path.chmod(0o600)
        process=subprocess.Popen([executable,'-p',str(path)],stdin=subprocess.DEVNULL,preexec_fn=parent_guard)
        try:return process.wait()
        finally:
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=2)
                except subprocess.TimeoutExpired:process.kill();process.wait()
