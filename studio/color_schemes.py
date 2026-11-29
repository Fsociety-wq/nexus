"""Install just a KDE colour palette from a downloaded repository."""
import configparser
import hashlib
import shutil
from pathlib import Path
from PySide6.QtCore import QObject, QProcess, QStandardPaths, QTimer


def find_schemes(root):
    root = Path(root).resolve()
    if not root.is_dir():
        return []
    result = []
    for path in root.rglob('*.colors'):
        if len(result) >= 150:
            break
        try:
            if '.git' in path.relative_to(root).parts or path.is_symlink() or not path.resolve().is_relative_to(root):
                continue
            if path.stat().st_size > 262144:
                continue
            cfg = configparser.ConfigParser(interpolation=None, strict=False)
            cfg.read(path, encoding='utf-8')
            if cfg.has_section('Colors:Window') and cfg.has_option('Colors:Window', 'BackgroundNormal'):
                result.append(path)
        except (OSError, configparser.Error, UnicodeError):
            continue
    return sorted(result, key=lambda p: str(p).casefold())


class ColorSchemes(QObject):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.error)
        self.callback = None
        self.step = None
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.process.kill)
        self.timeout.setInterval(10000)

    def apply(self, path, root, callback):
        if self.callback:
            callback('Зачекай, попередні кольори ще застосовуються.')
            return
        path = Path(path)
        if path not in find_schemes(root):
            callback('Файл кольорів не знайдено в цьому конфізі.')
            return
        reader = shutil.which('kreadconfig6')
        tool = shutil.which('plasma-apply-colorscheme')
        if not reader or not tool:
            callback('Для застосування кольорів потрібні інструменти KDE Plasma 6.')
            return
        self.callback = callback
        self.tool = tool
        self.path = path
        self.step = 'read'
        self.process.start(reader, ['--file', 'kdeglobals', '--group', 'General', '--key', 'ColorScheme', '--default', 'BreezeLight'])
        self.timeout.start()

    def restore(self, callback):
        if self.callback:
            callback('Зачекай, попередні кольори ще застосовуються.')
            return
        previous = str(self.settings.value('catalog_previous_color_scheme', ''))
        tool = shutil.which('plasma-apply-colorscheme')
        if not previous or not tool:
            callback('Збереженої попередньої схеми немає або інструмент KDE недоступний.')
            return
        self.callback = callback
        self.step = 'restore'
        self.process.start(tool, [previous])
        self.timeout.start()

    def error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.complete('Не вдалося запустити інструмент KDE: '+self.process.errorString())

    def finished(self, code, status):
        if not self.callback:
            return
        self.timeout.stop()
        output = bytes(self.process.readAllStandardOutput()).decode(errors='replace').strip()
        if code != 0 or status != QProcess.ExitStatus.NormalExit:
            self.complete('KDE не застосував кольори: '+(output or self.process.errorString())[:240])
            return
        if self.step == 'read':
            try:
                # Use a content-specific name; do not replace the user's themes.
                digest = hashlib.sha256(self.path.read_bytes()).hexdigest()[:12]
                dest = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'color-schemes'/f'Seasonal-{digest}.colors'
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.path, dest)
                if not self.settings.value('catalog_previous_color_scheme', ''):
                    self.settings.setValue('catalog_previous_color_scheme', output or 'BreezeLight')
                self.step = 'apply'
                self.process.start(self.tool, [dest.stem])
                self.timeout.start()
            except OSError as exc:
                self.complete(str(exc))
        else:
            if self.step == 'restore':
                self.settings.remove('catalog_previous_color_scheme')
            self.complete('Кольори KDE застосовано.' if self.step == 'apply' else 'Попередні кольори KDE повернуто.')

    def complete(self, message):
        self.timeout.stop()
        callback, self.callback = self.callback, None
        self.step = None
        if callback:
            callback(message)
