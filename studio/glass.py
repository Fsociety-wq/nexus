"""Reversible KDE glass preset; never rewrites themes or arbitrary window rules."""
import json
import re
import shutil
from pathlib import Path
from PySide6.QtCore import QObject, QProcess, QStandardPaths, QTimer

EFFECT = 'seasonal-glass'
MISSING = '__SEASONAL_ABSENT_83f2__'
KEYS = [('Plugins', EFFECT+'Enabled'), ('Plugins', 'blurEnabled'),
        ('Plugins', 'wobblywindowsEnabled'), ('Plugins', 'magiclampEnabled'),
        ('Effect-blur', 'BlurStrength'), ('Effect-'+EFFECT, 'ActiveOpacity'),
        ('Effect-'+EFFECT, 'InactiveOpacity')]
EFFECTS = [EFFECT, 'blur', 'wobblywindows', 'magiclamp']


def desired_config(active=94, inactive=86, blur=10, wobble=True, lamp=True):
    return {('Plugins', EFFECT+'Enabled'): 'true', ('Plugins', 'blurEnabled'): 'true',
            ('Plugins', 'wobblywindowsEnabled'): str(bool(wobble)).lower(),
            ('Plugins', 'magiclampEnabled'): str(bool(lamp)).lower(),
            ('Effect-blur', 'BlurStrength'): str(max(1, min(15, int(blur)))),
            ('Effect-'+EFFECT, 'ActiveOpacity'): str(max(65, min(100, int(active)))),
            ('Effect-'+EFFECT, 'InactiveOpacity'): str(max(65, min(100, int(inactive))))}


class GlassManager(QObject):
    def __init__(self, parent=None, state_path=None):
        super().__init__(parent)
        base = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))
        self.backup = Path(state_path) if state_path else base/'seasonal-overlay/glass-backup.json'
        self.busy = False
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.finished.connect(self.completed)
        self.process.errorOccurred.connect(self.process_error)
        self.current = None
        self.queue = []
        self.callback = None
        self.snapshot = None
        self.done = None
        self.qdbus = shutil.which('qdbus6') or shutil.which('qdbus')
        self.reader = shutil.which('kreadconfig6')
        self.writer = shutil.which('kwriteconfig6')
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.timed_out)
        self._timed_out = False

    def timed_out(self):
        self._timed_out = True
        if self.process:
            self.process.kill()

    def dbus(self, path, method, *args):
        return [self.qdbus, 'org.kde.KWin', path, method, *map(str, args)]

    def run(self, command, consumer=None, require_true=False):
        self.queue.append((command, consumer, require_true))

    def start(self, callback):
        if self.busy:
            callback(False, 'Зачекай, попередня зміна ще застосовується.')
            return False
        if not (self.qdbus and self.reader and self.writer):
            callback(False, 'Для режиму скла потрібні KDE Plasma 6, qdbus6 та інструменти KConfig.')
            return False
        self.busy = True
        self.callback = callback
        self.queue = []
        return True

    def apply(self, options, callback):
        if not self.start(callback):
            return
        try:
            dest = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'kwin/effects'/EFFECT
            shutil.copytree(Path(__file__).with_name('glass-effect'), dest, dirs_exist_ok=True)
            self.snapshot = self.read_backup() if self.backup.exists() else {'version': 1, 'keys': [], 'loaded': []}
        except (OSError, ValueError) as exc:
            self.finish(False, str(exc))
            return
        # Check the real compositor before touching any configuration.
        def preflight(output):
            if not self.backup.exists():
                self.snapshot['loaded'] = [name for name in EFFECTS if name in re.split(r'[\s,\[\]"\']+', output)]
                for group, key in KEYS:
                    self.run([self.reader, '--file', 'kwinrc', '--group', group, '--key', key, '--default', MISSING],
                             lambda value, group=group, key=key: self.snapshot['keys'].append([group, key, value]))
            self.run_save_and_apply(options)
        self.run(self.dbus('/Effects', 'org.freedesktop.DBus.Properties.Get', 'org.kde.kwin.Effects', 'loadedEffects'), preflight)
        self.advance()

    def run_save_and_apply(self, options):
        # A queue barrier writes the snapshot after all asynchronous reads finish.
        self.run(None, lambda _: self.save_backup())
        for (group, key), value in desired_config(**options).items():
            self.write(group, key, value)
        self.run(self.dbus('/KWin', 'org.kde.KWin.reconfigure'))
        for name, enabled in [(EFFECT, True), ('blur', True),
                              ('wobblywindows', options.get('wobble', True)),
                              ('magiclamp', options.get('lamp', True))]:
            self.effect_state(name, enabled)
        self.run(self.dbus('/Effects', 'org.kde.kwin.Effects.reconfigureEffect', 'blur'))
        self.run(self.dbus('/Effects', 'org.kde.kwin.Effects.reconfigureEffect', EFFECT))
        self.done = lambda: self.finish(True, 'Скляний стиль увімкнено. Прозорість — для звичайних вікон; розмиття — де його підтримує програма.')

    def save_backup(self):
        if not self.backup.exists():
            self.backup.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.backup.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.snapshot, ensure_ascii=False, indent=2))
            temporary.replace(self.backup)

    def read_backup(self):
        data = json.loads(self.backup.read_text())
        valid = isinstance(data, dict) and data.get('version') == 1
        rows = data.get('keys', []) if valid else []
        loaded = data.get('loaded', []) if valid else []
        valid = valid and isinstance(rows, list) and all(
            isinstance(row, list) and len(row) == 3 and all(isinstance(v, str) for v in row)
            for row in rows)
        valid = valid and {tuple(row[:2]) for row in rows} == set(KEYS) and len(rows) == len(KEYS)
        valid = valid and isinstance(loaded, list) and all(name in EFFECTS for name in loaded)
        if not valid:
            raise ValueError('Резервна копія налаштувань скла пошкоджена. Файл збережено для перевірки: '+str(self.backup))
        return data

    def restore(self, callback):
        if not self.start(callback):
            return
        if not self.backup.exists():
            self.finish(True, 'Збережених змін скла немає — повертати нічого.')
            return
        try:
            self.snapshot = self.read_backup()
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.finish(False, str(exc))
            return
        self.run(self.dbus('/Effects', 'org.freedesktop.DBus.Properties.Get', 'org.kde.kwin.Effects', 'loadedEffects'))
        for group, key, value in self.snapshot['keys']:
            self.write(group, key, value)
        self.run(self.dbus('/KWin', 'org.kde.KWin.reconfigure'))
        for name in EFFECTS:
            self.effect_state(name, name in self.snapshot['loaded'])
        self.run(self.dbus('/Effects', 'org.kde.kwin.Effects.reconfigureEffect', 'blur'))
        if EFFECT in self.snapshot['loaded']:
            self.run(self.dbus('/Effects', 'org.kde.kwin.Effects.reconfigureEffect', EFFECT))
        def restored():
            try:
                self.backup.unlink()
                self.finish(True, 'Попередні налаштування вікон та ефектів повернуто.')
            except OSError as exc:
                self.finish(False, str(exc))
        self.done = restored
        self.advance()

    def write(self, group, key, value):
        command = [self.writer, '--file', 'kwinrc', '--group', group, '--key', key]
        command += ['--delete'] if value == MISSING else [value]
        self.run(command)

    def effect_state(self, name, enabled):
        # loadEffect returns false when an effect is already loaded.
        def checked(output):
            answer = output.lower().strip()
            if answer not in ('true', 'false'):
                raise ValueError('KWin не повернув стан ефекту '+name)
            if enabled and answer == 'false':
                self.run(self.dbus('/Effects', 'org.kde.kwin.Effects.loadEffect', name), require_true=True)
            elif not enabled and answer == 'true':
                self.run(self.dbus('/Effects', 'org.kde.kwin.Effects.unloadEffect', name))
        self.run(self.dbus('/Effects', 'org.kde.kwin.Effects.isEffectLoaded', name), checked)

    def advance(self):
        if not self.queue:
            done, self.done = self.done, None
            if done:
                done()
            return
        command, consumer, require_true = self.queue.pop(0)
        if command is None:
            try:
                consumer('')
            except (OSError, ValueError) as exc:
                self.finish(False, str(exc))
                return
            self.advance()
            return
        self.current = (consumer, require_true)
        self._timed_out = False
        self.failed_start = False
        self.process.start(command[0], command[1:])
        self.timeout.start(6000)

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.failed_start = True
            self.completed()

    def completed(self, *_):
        if self.current is None:
            return
        consumer, require_true = self.current
        self.current = None
        self.timeout.stop()
        output = bytes(self.process.readAllStandardOutput()).decode(errors='replace').strip()
        okay = (not self._timed_out and not self.failed_start and self.process.exitStatus() == QProcess.ExitStatus.NormalExit
                and self.process.exitCode() == 0 and (not require_true or output.lower() == 'true'))
        if not okay:
            reason = 'KDE не відповідає.' if self._timed_out else (output or self.process.errorString())
            self.finish(False, 'Не вдалося завершити зміну: '+reason[:220]+
                        (' Можна повернути попередні налаштування кнопкою нижче.' if self.backup.exists() else ''))
            return
        if consumer:
            try:
                consumer(output)
            except (OSError, ValueError, TypeError) as exc:
                self.finish(False, str(exc))
                return
        self.advance()

    def finish(self, okay, message):
        self.busy = False
        self.queue = []
        self.done = None
        callback, self.callback = self.callback, None
        if callback:
            callback(okay, message)
