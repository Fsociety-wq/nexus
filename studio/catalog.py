"""A curated GitHub browser and download-only repository manager."""
import json
import re
import shutil
import uuid
from pathlib import Path
from PySide6.QtCore import Qt, QSize, QProcess, QProcessEnvironment, QStandardPaths, QTimer, QUrl
from PySide6.QtGui import QColor, QPixmap, QDesktopServices, QIcon, QPainter
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QComboBox, QLineEdit, QPushButton, QProgressBar, QApplication, QListView, QListWidgetItem, QCheckBox

from color_schemes import ColorSchemes, find_schemes
from catalog_preview import ScreenshotStore, ScreenshotLabel, ScreenshotDialog
from studio_favorites import read, toggle
from install_core import available_route

def load_catalog():
    data = json.loads(Path(__file__).with_name('github_catalog.json').read_text())
    for item in data['entries']:
        if not re.fullmatch(r'[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+', item['repo']):
            raise ValueError('Некоректний репозиторій у каталозі.')
        if not re.fullmatch(r'[a-z0-9-]+', item['id']):
            raise ValueError('Некоректний ідентифікатор каталогу.')
        for shot in item.get('screenshots', []):
            if QUrl(shot['url']).scheme() != 'https' or (shot.get('local') and Path(shot['local']).name != shot['local']):
                raise ValueError('Некоректне джерело прев’ю.')
    return data


class CatalogPage(QWidget):
    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.colors = ColorSchemes(panel.c.settings, self)
        QApplication.instance().aboutToQuit.connect(self.shutdown)
        self.data = load_catalog()
        self.items = self.data['entries']
        self.root = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'seasonal-overlay/github'
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.finished.connect(self.clone_finished)
        self.process.errorOccurred.connect(self.clone_error)
        self.staging = None
        self.target = None
        self.log = ''
        self.screenshots = ScreenshotStore(self)
        self.screenshots.loaded.connect(self.screenshot_loaded)
        self.screenshots.failed.connect(self.screenshot_failed)
        self.current_shot_key = None
        self.current_pixmap = QPixmap()
        self.current_item_id = None
        self.shot_index = 0
        self.viewer = None
        self.clone_timer = QTimer(self)
        self.clone_timer.setSingleShot(True)
        self.clone_timer.timeout.connect(self.cancel_clone)
        layout = QVBoxLayout(self)
        heading = QLabel('Теми, іконки та готові конфіги')
        heading.setStyleSheet('font-size:24px; font-weight:700; color:#c5dcff;')
        layout.addWidget(heading)
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Пошук стилю, автора чи середовища…')
        self.filter = QComboBox()
        self.filter.addItems(['Для KDE', 'Для Hyprland', 'Усі'])
        self.search.textChanged.connect(self.refresh)
        self.filter.currentIndexChanged.connect(self.refresh)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.filter)
        self.category = QComboBox()
        self.category.addItems(["Усі типи", "Теми", "Іконки", "Повні конфіги"])
        self.category.currentIndexChanged.connect(self.refresh)
        filters.addWidget(self.category)
        layout.addLayout(filters)
        favorites = QHBoxLayout()
        self.only_favorites = QCheckBox('Мої улюблені')
        self.only_favorites.toggled.connect(self.refresh)
        self.favorite = QPushButton('♡ Зберегти в улюблені')
        self.favorite.clicked.connect(self.favorite_project)
        favorites.addWidget(self.only_favorites)
        favorites.addStretch()
        favorites.addWidget(self.favorite)
        layout.addLayout(favorites)
        self.list = QListWidget()
        self.list.setViewMode(QListView.ViewMode.IconMode)
        self.list.setResizeMode(QListView.ResizeMode.Adjust)
        self.list.setMovement(QListView.Movement.Static)
        self.list.setIconSize(QSize(190, 105))
        self.list.setGridSize(QSize(220, 155))
        self.list.setWordWrap(True)
        self.list.setSpacing(5)
        self.list.setFixedHeight(185)
        self.list.currentRowChanged.connect(self.select)
        layout.addWidget(self.list)
        self.name = QLabel()
        self.name.setStyleSheet('font-size:20px; font-weight:700;')
        layout.addWidget(self.name)
        self.description = QLabel()
        self.description.setWordWrap(True)
        layout.addWidget(self.description)
        self.preview = ScreenshotLabel()
        self.preview.clicked.connect(self.open_large_preview)
        layout.addWidget(self.preview)
        shot_controls = QHBoxLayout()
        self.previous_shot = QPushButton('‹')
        self.previous_shot.setFixedWidth(42)
        self.previous_shot.clicked.connect(lambda: self.show_shot(self.shot_index-1))
        self.shot_label = QLabel()
        self.shot_label.setWordWrap(True)
        self.next_shot = QPushButton('›')
        self.next_shot.setFixedWidth(42)
        self.next_shot.clicked.connect(lambda: self.show_shot(self.shot_index+1))
        self.large_preview = QPushButton('Розгорнути прев’ю')
        self.large_preview.clicked.connect(self.open_large_preview)
        for widget in [self.previous_shot, self.shot_label, self.next_shot, self.large_preview]:
            shot_controls.addWidget(widget)
        shot_controls.setStretch(1, 1)
        layout.addLayout(shot_controls)
        self.preview_note = QLabel('Авторський скриншот · це приклад конфігу автора, не точна симуляція твого ПК')
        self.preview_note.setWordWrap(True)
        layout.addWidget(self.preview_note)
        self.requirements = QLabel()
        self.requirements.setWordWrap(True)
        layout.addWidget(self.requirements)
        links = QHBoxLayout()
        self.source_button = QPushButton('GitHub / інструкція автора ↗')
        self.source_button.clicked.connect(self.open_repo)
        self.preview_button = QPushButton('Оновити скриншот із мережі')
        self.preview_button.clicked.connect(lambda: self.fetch_preview(force=True))
        links.addWidget(self.source_button)
        links.addWidget(self.preview_button)
        layout.addLayout(links)
        downloads = QHBoxLayout()
        self.download = QPushButton('Завантажити конфіг у бібліотеку')
        self.download.clicked.connect(self.clone)
        self.open_folder = QPushButton('Відкрити завантажену папку')
        self.open_folder.clicked.connect(self.show_folder)
        downloads.addWidget(self.download)
        downloads.addWidget(self.open_folder)
        layout.addLayout(downloads)
        self.install_button = QPushButton('Встановити й застосувати конфіг…')
        self.install_button.setProperty('role','primary')
        self.install_button.clicked.connect(self.open_installer)
        layout.addWidget(self.install_button)
        palette_row = QHBoxLayout()
        self.schemes = QComboBox()
        self.schemes.setMinimumWidth(150)
        self.apply_colors = QPushButton('Застосувати кольори KDE')
        self.apply_colors.clicked.connect(self.use_colors)
        palette_row.addWidget(self.schemes, 1)
        palette_row.addWidget(self.apply_colors)
        layout.addLayout(palette_row)
        restore_colors = QPushButton('Повернути попередні кольори KDE')
        restore_colors.clicked.connect(lambda: self.colors.restore(self.panel.note))
        layout.addWidget(restore_colors)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.cancel = QPushButton('Скасувати завантаження')
        self.cancel.clicked.connect(self.cancel_clone)
        self.cancel.hide()
        layout.addWidget(self.cancel)
        note = QLabel('Кнопка «Встановити й застосувати» відкриває майстер із планом і резервною копією. Повні профілі можуть змінювати панелі, скорочення клавіш і системні компоненти. Hyprland потребує іншої сесії; для ML4W використовується офіційний Dotfiles Installer.')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.attribution = QLabel('Джерела: оригінальні репозиторії авторів · перевірено '+self.data['checked'])
        self.attribution.setWordWrap(True)
        layout.addWidget(self.attribution)
        layout.addStretch()
        self.refresh()

    def refresh(self, *_):
        text = self.search.text().casefold()
        env = ['KDE', 'Hyprland', None][self.filter.currentIndex()]
        self.visible_items = [item for item in self.items if (not env or item['environment'] == env)
            and (not self.only_favorites.isChecked() or item['id'] in read(self.panel.c.settings,'catalog'))
            and (self.category.currentIndex() == 0 or (self.category.currentIndex() == 1 and item['kind'] == 'Тема') or (self.category.currentIndex() == 2 and item['kind'] == 'Іконки') or (self.category.currentIndex() == 3 and item['kind'] not in ('Тема','Іконки')))
            and text in (' '.join([item['name'], item['repo'], item['description'], item['environment']])).casefold()]
        self.list.clear()
        for item in self.visible_items:
            tile = QListWidgetItem(item['name']+'\n'+item['environment']+' · '+item['kind'])
            tile.setData(Qt.ItemDataRole.UserRole, item['id'])
            tile.setToolTip(item['description'])
            tile.setIcon(self.thumbnail(item))
            self.list.addItem(tile)
        if self.visible_items:
            self.list.setCurrentRow(0)
        else:
            self.select(-1)

    def favorite_project(self):
        item=self.selected()
        if not item:return
        toggle(self.panel.c.settings,'catalog',item['id'])
        if self.only_favorites.isChecked():self.refresh()
        else:self.select()

    def selected(self):
        row = self.list.currentRow()
        return self.visible_items[row] if 0 <= row < len(self.visible_items) else None

    def select(self, *_):
        item = self.selected()
        self.favorite.setEnabled(item is not None)
        self.favorite.setText('♥ Збережено' if item and item['id'] in read(self.panel.c.settings,'catalog') else '♡ Зберегти в улюблені')
        self.preview.clear()
        self.schemes.clear()
        self.apply_colors.setEnabled(False)
        self.preview.setText('Обери конфіг, щоб переглянути його вигляд.')
        self.current_pixmap = QPixmap()
        self.current_shot_key = None
        self.large_preview.setEnabled(False)
        self.install_button.setEnabled(False)
        self.shot_label.clear()
        self.previous_shot.setEnabled(False)
        self.next_shot.setEnabled(False)
        for button in [self.source_button, self.download, self.preview_button, self.open_folder]:
            button.setEnabled(item is not None)
        if not item:
            self.name.setText('Нічого не знайдено')
            self.description.clear()
            self.requirements.clear()
            return
        self.install_button.setEnabled(available_route(item) is not None)
        self.name.setText(item['name'])
        self.description.setText(item['description'])
        self.requirements.setText(f"{item.get('analysis', '')}\n{item['environment']} · {item['requirements']}\nЛіцензія: {item['license']}")
        if self.current_item_id != item['id']:
            self.shot_index = 0
        self.current_item_id = item['id']
        self.show_shot(self.shot_index)
        self.preview_button.setEnabled(bool(item.get('screenshots')))
        self.open_folder.setEnabled((self.root/item['id']/'.git').is_dir())
        self.download.setEnabled(self.staging is None)
        if item['environment'] == 'KDE':
            root = self.root/item['id']
            for path in find_schemes(root):
                self.schemes.addItem(str(path.relative_to(root)), str(path))
            self.apply_colors.setEnabled(self.schemes.count() > 0)
        if not self.schemes.count():
            self.schemes.addItem('Спочатку завантаж конфіг із .colors')

    def open_repo(self):
        item = self.selected()
        if item:
            QDesktopServices.openUrl(QUrl('https://github.com/'+item['repo']+'#readme'))

    def show_folder(self):
        item = self.selected()
        if item and (self.root/item['id']/'.git').is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.root/item['id'])))

    def thumbnail(self, item):
        shots = item.get('screenshots', [])
        pixmap = self.screenshots.thumbnail(shots[0]) if shots else QPixmap()
        if not pixmap.isNull():
            return QIcon(pixmap.scaled(190, 105, Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation))
        placeholder = QPixmap(190, 105)
        placeholder.fill(QColor(item['colors'][0]))
        painter = QPainter(placeholder)
        painter.setPen(QColor(item['colors'][2]))
        painter.drawText(placeholder.rect(), Qt.AlignmentFlag.AlignCenter, 'Прев’ю онлайн')
        painter.end()
        return QIcon(placeholder)

    def show_shot(self, index):
        item = self.selected()
        shots = item.get('screenshots', []) if item else []
        if not shots:
            self.preview.setText('Авторський скриншот поки недоступний. Відкрий README для прикладів.')
            self.shot_label.clear()
            self.large_preview.setEnabled(False)
            return
        self.shot_index = index % len(shots)
        shot = shots[self.shot_index]
        self.current_shot_key = self.screenshots.key(shot)
        self.current_pixmap = QPixmap()
        self.large_preview.setEnabled(False)
        self.preview.setText('Завантажую авторський скриншот…')
        self.shot_label.setText(f"{self.shot_index+1} / {len(shots)} · {shot['name']}")
        self.previous_shot.setEnabled(len(shots) > 1)
        self.next_shot.setEnabled(len(shots) > 1)
        self.screenshots.request(shot)

    def fetch_preview(self, force=False):
        item = self.selected()
        shots = item.get('screenshots', []) if item else []
        if shots:
            self.screenshots.request(shots[self.shot_index], force=force)

    def screenshot_loaded(self, key, pixmap):
        if key == self.current_shot_key:
            self.current_pixmap = pixmap
            self.preview.setPixmap(pixmap)
            self.large_preview.setEnabled(True)
        for index, item in enumerate(self.visible_items):
            shots = item.get('screenshots', [])
            if shots and self.screenshots.key(shots[0]) == key:
                self.list.item(index).setIcon(self.thumbnail(item))

    def screenshot_failed(self, key, message):
        if key == self.current_shot_key:
            if self.current_pixmap.isNull():
                self.preview.setText(message)
            else:
                self.panel.note(message+' Залишено збережений скриншот.')

    def open_large_preview(self):
        item = self.selected()
        if not item or self.current_pixmap.isNull():
            return
        if self.viewer:
            self.viewer.close()
            self.viewer.deleteLater()
        title = item['name']+' · '+item['screenshots'][self.shot_index]['name']
        self.viewer = ScreenshotDialog(self.current_pixmap, title, self)
        self.viewer.show()

    def clone(self):
        item = self.selected()
        if not item or self.staging is not None:
            return
        git = shutil.which('git')
        if not git:
            self.panel.note('Для завантаження конфігів потрібен git.')
            return
        self.target = self.root/item['id']
        if self.target.exists():
            self.panel.note('Папка цього конфігу вже існує. Відкрий її або вибери інший конфіг.')
            return
        try:
            self.root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.panel.note(str(exc))
            return
        self.staging = self.root/('.partial-'+uuid.uuid4().hex)
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert('GIT_TERMINAL_PROMPT', '0')
        environment.insert('GIT_CONFIG_NOSYSTEM', '1')
        self.process.setProcessEnvironment(environment)
        self.download.setEnabled(False)
        self.progress.show()
        self.cancel.show()
        self.panel.note('Завантажую файли '+item['repo']+'…')
        self.log = ''
        self.process.start(git, ['-c', 'core.hooksPath=/dev/null', 'clone', '--depth', '1', '--',
            'https://github.com/'+item['repo']+'.git', str(self.staging)])
        self.clone_timer.start(180000)

    def clone_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.clone_finished(-1, QProcess.ExitStatus.CrashExit)

    def cancel_clone(self):
        if self.staging is not None:
            self.process.kill()

    def clone_finished(self, code, status):
        if self.staging is None:
            return
        self.clone_timer.stop()
        path, self.staging = self.staging, None
        output = bytes(self.process.readAllStandardOutput()).decode(errors='replace')[-600:]
        try:
            if code == 0 and status == QProcess.ExitStatus.NormalExit and (path/'.git').is_dir() and not self.target.exists():
                path.rename(self.target)
                self.panel.note('Конфіг завантажено. Можна відкрити майстер застосування або README автора.')
            else:
                if path.exists():
                    shutil.rmtree(path)
                self.panel.note('Завантаження не завершено: '+(output.strip() or self.process.errorString())[:250])
        except OSError as exc:
            self.panel.note(str(exc))
        self.progress.hide()
        self.cancel.hide()
        self.select()

    def use_colors(self):
        item = self.selected()
        path = self.schemes.currentData()
        if item and path:
            self.colors.apply(path, self.root/item['id'], self.panel.note)

    def shutdown(self):
        self.screenshots.shutdown()
        if self.staging is not None:
            self.process.kill()
            self.process.waitForFinished(1200)

    def open_installer(self):
        item = self.selected()
        if not item:
            return
        page = self.panel.installer_page
        if page.choose(item['id']):
            self.panel.nav_search.clear()
            for index in range(self.panel.tabs.count()):
                if getattr(self.panel.tabs.widget(index), 'studio_page', None) is page:
                    self.panel.navigation.setCurrentRow(index)
                    break
