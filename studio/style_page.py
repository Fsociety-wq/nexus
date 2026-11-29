"""A small gallery of complete looks for the desktop studio."""
import json
import random
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton, QCheckBox, QInputDialog, QFileDialog, QGridLayout
from studio_design import StyleCard
from studio_favorites import read, toggle
from styles import BUILTINS, DESCRIPTIONS, StyleLibrary, apply, capture


class StylesPage(QWidget):
    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.c = panel.c
        self.library = StyleLibrary(self.c.settings)
        self.preview = None
        self.cards = {}
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        title = QLabel('Обери настрій')
        title.setStyleSheet('font-size:24px; font-weight:600;')
        layout.addWidget(title)
        self.card_grid = QGridLayout()
        self.card_grid.setSpacing(10)
        layout.addLayout(self.card_grid)
        selected = QHBoxLayout()
        self.selector = QComboBox()
        self.selection_name = QLabel()
        selected.addWidget(self.selection_name,1)
        self.favorite = QPushButton('♡')
        self.favorite.setToolTip('Додати або прибрати стиль з улюблених')
        self.favorite.clicked.connect(self.favorite_style)

        self.use = QPushButton('Встановити цей стиль')
        self.use.setProperty('role','primary')
        self.use.clicked.connect(self.use_style)
        selected.addWidget(self.use)
        layout.addLayout(selected)
        self.description = QLabel()
        self.description.setObjectName('Subtitle')
        self.description.setWordWrap(True)
        layout.addWidget(self.description)
        self.with_wallpaper = QCheckBox('Також змінити шпалери')
        layout.addWidget(self.with_wallpaper)
        self.preview_toggle = QPushButton('Показати анімоване прев’ю')
        self.preview_toggle.setCheckable(True)
        self.preview_toggle.toggled.connect(self.toggle_preview)
        self.preview_layout = layout
        self.more = QPushButton('Більше можливостей')
        self.more.setCheckable(True)
        layout.addWidget(self.more)
        self.advanced = QWidget()
        extra = QVBoxLayout(self.advanced)
        extra.setContentsMargins(0,0,0,0)
        extra.addWidget(self.selector)
        extra.addWidget(self.favorite)
        extra.addWidget(self.preview_toggle)
        controls = QHBoxLayout()
        self.only_favorites = QCheckBox('Улюблені')
        self.only_favorites.toggled.connect(self.build_cards)
        self.show_all = QCheckBox('Усі стилі')
        self.show_all.toggled.connect(self.build_cards)
        surprise = QPushButton('Здивуй мене')
        surprise.clicked.connect(self.surprise)
        for widget in [self.only_favorites,self.show_all,surprise]:controls.addWidget(widget)
        extra.addLayout(controls)
        for label,handler in [('Зберегти мій стиль…',self.save_style),('Експортувати стиль…',self.export_style),('Імпортувати стиль…',self.import_style)]:
            button=QPushButton(label)
            button.clicked.connect(handler)
            extra.addWidget(button)
        self.remove=QPushButton('Прибрати власний стиль')
        self.remove.clicked.connect(self.remove_style)
        extra.addWidget(self.remove)
        layout.addWidget(self.advanced)
        self.advanced.hide()
        self.more.toggled.connect(self.advanced.setVisible)
        self.more.toggled.connect(lambda enabled:self.preview_toggle.setChecked(False) if not enabled else None)
        undo=QPushButton('Повернути попередній стиль')
        undo.clicked.connect(self.undo)
        extra.addWidget(undo)
        layout.addStretch()
        self.selector.currentTextChanged.connect(self.select)
        self.reload()

    def toggle_preview(self,enabled):
        if enabled and self.preview is None:
            from PySide6.QtQuickWidgets import QQuickWidget
            self.preview=QQuickWidget()
            self.preview.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
            self.preview.setFixedHeight(135)
            self.preview.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name('wallpaper')/'contents/ui/Scene.qml')))
            self.preview_layout.insertWidget(self.preview_layout.indexOf(self.more),self.preview)
        if self.preview:
            self.preview.setVisible(enabled)
            self.select(self.selector.currentText())
            if self.preview.rootObject():self.preview.rootObject().setProperty('paused',not enabled or not self.isVisible() or not self.preview.isVisible())
        self.preview_toggle.setText('Сховати прев’ю' if enabled else 'Показати анімоване прев’ю')

    def reload(self, selected=None):
        self.selector.blockSignals(True)
        self.selector.clear()
        self.selector.addItems(list(BUILTINS)+list(self.library.custom))
        if selected:
            self.selector.setCurrentText(selected)
        self.selector.blockSignals(False)
        self.build_cards()
        self.select(self.selector.currentText())

    def select(self, name):
        if not name:
            return
        self.selection_name.setText(name)
        self.description.setText(DESCRIPTIONS.get(name, 'Твоя збережена комбінація ефектів, годинника й рекомендованого фону.'))
        self.remove.setEnabled(name in self.library.custom)
        self.favorite.setText('♥' if name in read(self.c.settings,'styles') else '♡')
        for key,card in self.cards.items():card.setChecked(key==name)
        if self.preview and self.preview.rootObject():
            data = self.library.get(name)
            mode = data['wallpaper']['scene']
            self.preview.setVisible(self.preview_toggle.isChecked() and mode not in ('gif', 'video', 'image', 'playlist'))
            from wallpaper_extras import day_scene
            from datetime import datetime
            self.preview.rootObject().setProperty('mode', day_scene(datetime.now().hour) if mode=='daycycle' else mode)
            self.preview.rootObject().setProperty('speed', data['wallpaper']['speed'])
            self.preview.rootObject().setProperty('paused',not self.preview.isVisible() or not self.isVisible())

    def shortcut(self,section):
        self.panel.nav_search.clear()
        if section:
            from appearance_pages import show_page
            show_page(self.panel,getattr(self.panel,section))
        else:self.panel.navigation.setCurrentRow(1)

    def build_cards(self,*_):
        while self.card_grid.count():
            item=self.card_grid.takeAt(0)
            if item.widget():item.widget().deleteLater()
        self.cards={}
        names=list(BUILTINS)+list(self.library.custom)
        if self.only_favorites.isChecked():
            favorites=read(self.c.settings,'styles')
            names=[name for name in names if name in favorites]
        if not self.show_all.isChecked():names=names[:6]
        for index,name in enumerate(names):
            data=self.library.get(name)
            card=StyleCard(name,data['wallpaper']['scene'])
            card.clicked.connect(lambda checked=False,name=name:self.choose_card(name))
            card.setChecked(name==self.selector.currentText())
            self.cards[name]=card
            self.card_grid.addWidget(card,index//3,index%3)
        if not names:
            label=QLabel('Тут будуть улюблені стилі. Обери стиль зі списку та натисни ♡.')
            label.setWordWrap(True)
            self.card_grid.addWidget(label,0,0,1,3)

    def choose_card(self,name):
        self.selector.setCurrentText(name)
        self.select(name)

    def favorite_style(self):
        name=self.selector.currentText()
        if not name:return
        toggle(self.c.settings,'styles',name)
        self.build_cards();self.select(name)

    def surprise(self):
        names=[self.selector.itemText(i) for i in range(self.selector.count()) if self.selector.itemText(i)!=self.selector.currentText() and self.selector.itemText(i)!='Dotline']
        if self.only_favorites.isChecked():names=[name for name in names if name in read(self.c.settings,'styles')]
        if not names:self.panel.note('Додай ще один стиль в улюблені або вимкни фільтр.');return
        self.selector.setCurrentText(random.choice(names))
        self.panel.note('Новий настрій для перегляду. Якщо подобається — натисни «Застосувати».')

    def use_style(self):
        if self.selector.currentText()=='Dotline':
            self.panel.open_section(12)
            return
        if self.with_wallpaper.isChecked() and self.panel.process is not None:
            self.panel.note('Зачекай, шпалери ще застосовуються.')
            return
        try:
            name = self.selector.currentText()
            data = self.library.get(name)
            if self.with_wallpaper.isChecked() and data['wallpaper']['scene'] in ('gif', 'video', 'image'):
                if not Path(data['wallpaper']['source']).is_file():
                    raise ValueError('Файл шпалер цього стилю не знайдений. Вимкни застосування фону або вибери файл знову.')
            apply(self.c, data)
            self.panel.refresh_appearance_controls()
            self.panel.note(f'Стиль «{name}» застосовано.' + (' Оверлей зараз на паузі.' if self.c.paused else ''))
            if self.with_wallpaper.isChecked():
                self.panel.apply_wallpaper()
        except (ValueError, TypeError, KeyError) as exc:
            self.panel.note(str(exc))

    def save_style(self):
        name, okay = QInputDialog.getText(self, 'Зберегти власний стиль', 'Назва стилю (до 40 символів):')
        if not okay:
            return
        try:
            name = self.library.save(name, capture(self.c))
            self.reload(name)
            self.panel.note(f'Стиль «{name}» збережено.')
        except (ValueError, TypeError) as exc:
            self.panel.note(str(exc))

    def remove_style(self):
        self.library.remove(self.selector.currentText())
        self.reload()
        self.panel.note('Власний стиль прибрано зі списку.')

    def undo(self):
        try:
            stored = self.c.settings.value('previous_appearance', '')
            if not stored:
                self.panel.note('Спочатку застосуй один зі стилів.')
                return
            apply(self.c, json.loads(stored), remember=False)
            self.panel.refresh_appearance_controls()
            self.panel.note('Попередні налаштування ефектів і годинника повернуто.')
        except (ValueError, TypeError, KeyError) as exc:
            self.panel.note(str(exc))

    def hideEvent(self, event):
        if self.preview and self.preview.rootObject():
            self.preview.rootObject().setProperty('paused', True)
        super().hideEvent(event)

    def showEvent(self, event):
        if self.preview and self.preview.rootObject():
            self.preview.rootObject().setProperty('paused', not self.preview_toggle.isChecked() or not self.preview.isVisible())
        super().showEvent(event)

    def export_style(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Експорт стилю', str(Path.home()/'my-desktop-style.json'), 'Стиль (*.json)')
        if not path:
            return
        try:
            name = self.selector.currentText()
            payload = dict(format='seasonal-style-v1', name=name, style=self.library.get(name))
            Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
            self.panel.note('Стиль експортовано. Можна поділитися JSON-файлом.')
        except (OSError, ValueError, KeyError) as exc:
            self.panel.note(str(exc))

    def import_style(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Імпорт стилю', str(Path.home()), 'Стиль (*.json)')
        if not path:
            return
        try:
            if Path(path).stat().st_size > 262144:
                raise ValueError('Файл стилю завеликий.')
            payload = json.loads(Path(path).read_text(encoding='utf-8'))
            if not isinstance(payload, dict) or payload.get('format') != 'seasonal-style-v1':
                raise ValueError('Це не файл стилю «Пори року».')
            name = payload.get('name', 'Імпортований стиль')
            if not isinstance(name, str):
                raise ValueError('Некоректна назва стилю.')
            name = name[:29].strip() or 'Імпортований стиль'
            if name in BUILTINS or name in self.library.custom:
                base = name
                number = 1
                while name in BUILTINS or name in self.library.custom:
                    name = f'{base} ({number})'
                    number += 1
            name = self.library.save(name, payload['style'])
            self.reload(name)
            self.panel.note('Стиль імпортовано. Натисни «Застосувати стиль», щоб увімкнути.')
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
            self.panel.note(str(exc))
