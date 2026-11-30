"""Native per-window layer-shell on Hyprland; ordinary studio windows stay xdg-shell."""
import ctypes,hashlib,json,os,shlex,shutil,subprocess,sys,tempfile
from pathlib import Path


def is_hyprland(env=None):
    env=os.environ if env is None else env
    return bool(env.get('HYPRLAND_INSTANCE_SIGNATURE') or 'hyprland' in env.get('XDG_CURRENT_DESKTOP','').lower().split(':'))


def choose_backend(arguments,env):
    if '--hyprland' in arguments and '--compat-overlay' in arguments:raise ValueError('Choose --hyprland or --compat-overlay.')
    mode='hyprland' if '--hyprland' in arguments else 'compat' if '--compat-overlay' in arguments else env.get('SEASONAL_OVERLAY_BACKEND','auto')
    if mode not in ('auto','compat','hyprland'):raise ValueError('Unknown overlay backend.')
    return ('hyprland' if is_hyprland(env) and env.get('WAYLAND_DISPLAY') else 'compat') if mode=='auto' else mode


def build_bridge(cache=None):
    from PySide6.QtCore import qVersion
    source=Path(__file__).parent/'native/layer_bridge.cpp'
    system_library=Path('/usr/lib/libLayerShellQtInterface.so.6')
    try:
        stat=system_library.stat();identity=str(system_library.resolve())+':'+str(stat.st_size)+':'+str(stat.st_mtime_ns)
    except OSError:identity='unavailable'
    digest=hashlib.sha256(source.read_bytes()+qVersion().encode()+identity.encode()).hexdigest()[:20]
    directory=Path(cache or Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'seasonal-overlay/native')/digest
    target=directory/'layer-bridge.so'
    metadata=directory/'bridge.json'
    try:
        if target.is_file() and not target.is_symlink() and target.stat().st_size<4*1024*1024 and metadata.is_file() and not metadata.is_symlink() and metadata.stat().st_size<4096:
            record=json.loads(metadata.read_text())
            if record.get('sha256')==hashlib.sha256(target.read_bytes()).hexdigest():return target
    except (OSError,ValueError):pass
    compiler=shutil.which('c++');pkg=shutil.which('pkg-config')
    if not compiler or not pkg:raise RuntimeError('Для режиму Hyprland потрібні base-devel, pkgconf, qt6-base та layer-shell-qt. Пакети автоматично не встановлюються. Або запусти --compat-overlay.')
    flags=subprocess.run([pkg,'--cflags','--libs','Qt6Gui'],capture_output=True,text=True,timeout=10)
    if flags.returncode:raise RuntimeError('Не знайдено заголовки Qt6Gui для native overlay: '+flags.stderr[:200])
    native_version=subprocess.run([pkg,'--modversion','Qt6Gui'],capture_output=True,text=True,timeout=10)
    if native_version.returncode or native_version.stdout.strip().split('.')[:2]!=qVersion().split('.')[:2]:raise RuntimeError('Версії Qt для PySide6 і layer-shell збірки не збігаються. Використай системний python-pyside6 або --compat-overlay.')
    directory.mkdir(parents=True,exist_ok=True)
    fd,temporary=tempfile.mkstemp(suffix='.so',dir=directory);os.close(fd)
    try:
        result=subprocess.run([compiler,'-std=c++17','-shared','-fPIC','-O2',str(source),'-o',temporary,*shlex.split(flags.stdout),'-lLayerShellQtInterface'],capture_output=True,text=True,timeout=60)
        if result.returncode:raise RuntimeError('Не вдалося зібрати Wayland backend. Потрібен layer-shell-qt. '+result.stderr[:500])
        os.replace(temporary,target)
        record=json.dumps({'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'qt':qVersion()})
        fd,marker=tempfile.mkstemp(dir=directory,suffix='.json')
        try:
            with os.fdopen(fd,'w') as stream:stream.write(record)
            os.replace(marker,metadata)
        finally:Path(marker).unlink(missing_ok=True)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return target


class NativeLayer:
    def __init__(self,library=None):
        self.library=ctypes.CDLL(str(library or build_bridge()))
        self.library.seasonal_layer_attach.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
        self.library.seasonal_layer_attach.restype=ctypes.c_int
    def attach(self,window,screen):
        import shiboken6
        if not self.library.seasonal_layer_attach(shiboken6.getCppPointer(window)[0],shiboken6.getCppPointer(screen)[0]):raise RuntimeError('LayerShellQt не створив поверхню ефектів.')


def frame_budget(fps,mode,geometry,scale=1):
    if mode!='hyprland':return fps
    # CPU QPainter: keep the stored user FPS intact; cap only this runtime mode.
    return min(fps,24 if geometry.width()*geometry.height()*scale*scale>=3000*2000 else 30)
