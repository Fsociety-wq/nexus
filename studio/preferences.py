"""Small runtime preferences and managed desktop autostart."""
import sys
from pathlib import Path
from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QCheckBox, QPushButton, QComboBox

MARKER = 'X-SeasonalOverlay-Managed=true'


def autostart_path():
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.ConfigLocation))/'autostart/seasonal-studio-managed.desktop'


def autostart_enabled():
    path = autostart_path()
    return path.is_file() and MARKER in path.read_text(errors='replace')


def set_autostart(enabled):
    path = autostart_path()
    if path.is_symlink() or (path.exists() and MARKER not in path.read_text(errors='replace')):
        raise ValueError('Файл автозапуску змінено вручну. Перевір його в параметрах KDE → Автозапуск.')
    if not enabled:
        path.unlink(missing_ok=True)
        return
    def quote(value):
        return '"'+str(value).replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%')+'"'
    script = Path(__file__).with_name('main.py')
    text = '\n'.join(['[Desktop Entry]', 'Type=Application', 'Name=Пори року · Desktop Studio',
        f'Exec={quote(sys.executable)} {quote(script)}', 'Terminal=false', 'StartupNotify=false', MARKER, ''])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class PreferencesPage(QWidget):
    def __init__(self, panel):
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel('Невеликі налаштування для щодня')
        title.setWordWrap(True)
        title.setStyleSheet('font-size:23px; font-weight:700;')
        layout.addWidget(title)
        backend=QComboBox();backend.setObjectName('overlay-backend-choice')
        for label,key in [('Автоматично визначати середовище','auto'),('Hyprland · native Wayland, легкий режим','hyprland'),('KDE / XWayland · сумісність','compat')]:backend.addItem(label,key)
        backend.setCurrentIndex(max(0,backend.findData(str(panel.c.settings.value('overlay_backend','auto')))))
        def change_backend(index):
            panel.c.settings.setValue('overlay_backend',backend.itemData(index))
            panel.note('Режим збережено. Заверши програму через трей і запусти знову. Вікно студії залишається звичайним вікном.')
        backend.currentIndexChanged.connect(change_backend)
        layout.addWidget(QLabel('Режим оверлею · застосовується після перезапуску'))
        layout.addWidget(backend)
        backend_note=QLabel('Hyprland: поверхні Wayland без захоплення клавіатури, до 30 FPS (24 для 4K), автопауза в повноекранних програмах за вибором. Курсорні прикраси тут вимкнені: глобальна позиція курсора недоступна через звичайний Wayland API. KDE-теми й скло потребують сеансу Plasma.')
        backend_note.setWordWrap(True);layout.addWidget(backend_note)
        startup = QCheckBox('Запускати ефекти разом із входом у систему')
        startup.setChecked(autostart_enabled())
        def toggle(value):
            try:
                set_autostart(value)
                panel.note('Автозапуск увімкнено.' if value else 'Автозапуск вимкнено.')
            except (OSError, ValueError) as exc:
                startup.blockSignals(True)
                startup.setChecked(not value)
                startup.blockSignals(False)
                panel.note(str(exc))
        startup.toggled.connect(toggle)
        layout.addWidget(startup)
        text = QLabel('Програма працює в системному треї. Подвійний клік по сніжинці відкриває студію. Закриття цього вікна залишає ефекти працювати; завершити програму можна через «Вихід» у треї.\n\nУ вкладці «Ефекти» можна обрати 15–60 FPS. Для спокійної анімації зазвичай достатньо 20–30. Усі накладки пропускають кліки.\n\nТаймер фокусу має власну паузу. Живі шпалери й скляний ефект працюють усередині KDE та мають окремі кнопки повернення налаштувань.')
        text.setWordWrap(True)
        layout.addWidget(text)
        automation=QPushButton('Ігровий режим, батарея та екрани…')
        automation.clicked.connect(lambda:panel.open_section(14))
        layout.addWidget(automation)
        docs = QPushButton('Відкрити інструкцію програми')
        def open_docs():
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(__file__).with_name('README.md'))))
        docs.clicked.connect(open_docs)
        layout.addWidget(docs)
        layout.addStretch()
