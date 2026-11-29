"""Customization controls, animated stickers and native Plasma wallpapers."""
import json
import shutil
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QSize, QRectF, QUrl, QProcess, QStandardPaths
from PySide6.QtGui import QColor, QMovie, QImageReader, QIcon, QDesktopServices, QPixmap
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QPushButton, QTabWidget, QWidget, QComboBox, QSlider, QFileDialog,
    QSpinBox, QStackedWidget, QMenu, QListWidget, QListWidgetItem, QLineEdit, QFrame, QColorDialog, QCheckBox, QScrollArea)
from style_page import StylesPage
from catalog import CatalogPage
from preferences import PreferencesPage
from installer_page import InstallerPage
from appearance_pages import ThemeLibraryPage, TypographyIconsPage, AnimationsPage
from ui_icons import icon, ICONS
from studio_design import STYLE
from holiday_page import HolidayPage
from playback_page import PlaybackPage
from workshop_page import WorkshopPage
from dotline_page import DotlinePage
from nothing_shell_page import NothingShellPage
from simple_home import SimpleHome
from lazy_page import LazyArea
from monitor_profiles import desktop_filter
from wallpaper_files import wallpaper_kind, IMAGES, VIDEOS
from wallpaper_extras import build_playlist, parse_playlist, day_scene, accent_from_image

PLUGIN = 'local.seasonal.studio'
SCENES = [('Північне сяйво', 'aurora'), ('Зоряне небо з метеорами', 'stars'),
          ('Неоновий дощ', 'rain'), ('Теплий захід сонця', 'sunset'), ('Рожевий вечір', 'sakura'), ('Океанські хвилі', 'ocean'), ('Цифровий світ', 'matrix'), ('День → вечір → ніч', 'daycycle'), ('Моя черга шпалер', 'playlist'), ('Власне зображення', 'image'), ('Власна GIF-анімація', 'gif'), ('Власне відео', 'video')]


def wallpaper_script(mode, source='', speed=1., restore=False, paused=None, target=None):
    group = json.dumps(['Wallpaper', PLUGIN, 'General'])
    if paused is not None:
        body = f'if(d.wallpaperPlugin==={json.dumps(PLUGIN)}){{d.currentConfigGroup={group};d.writeConfig("Paused",{json.dumps(paused)});}}'
    elif restore:
        body = f'''if(d.wallpaperPlugin==={json.dumps(PLUGIN)}){{
            d.currentConfigGroup={group};
            d.wallpaperPlugin=d.readConfig("OriginalPlugin","org.kde.image");}}'''
    else:
        # Store the previous plugin in each containment; its own config is untouched.
        body = f'''var old=d.wallpaperPlugin;
            d.currentConfigGroup={group};
            if(old!=={json.dumps(PLUGIN)}) d.writeConfig("OriginalPlugin",old);
            d.writeConfig("Scene",{json.dumps(mode)});
            d.writeConfig("Source",{json.dumps(source)});
            d.writeConfig("Speed",{json.dumps(speed)});
            d.writeConfig("Paused",false);
            d.wallpaperPlugin={json.dumps(PLUGIN)};'''
    return f'var ds=desktopsForActivity(currentActivity()); {desktop_filter(target)} if(!ds.length) throw new Error("Робочі столи не знайдені"); for(var i=0;i<ds.length;i++){{var d=ds[i];{body}}} print("SEASONAL_OK");'


class Stickers:
    def __init__(self, settings):
        self.settings = settings
        self.items = []
        try:
            stored = json.loads(settings.value('stickers', '[]'))
            for spec in stored[:8]:
                try:
                    self.add(spec, save=False)
                except (ValueError, KeyError, TypeError):
                    pass
        except (ValueError, TypeError):
            pass

    def add(self, spec, save=True):
        if len(self.items) >= 8:
            raise ValueError('Можна додати до 8 GIF одночасно.')
        path = Path(spec['path'])
        if not path.is_file():
            raise ValueError('Файл GIF не знайдено.')
        reader = QImageReader(str(path))
        size = reader.size()
        if not reader.canRead() or size.width() * size.height() > 16_000_000:
            raise ValueError('Не вдалося прочитати анімацію або кадр завеликий (максимум 16 Мп).')
        clean = dict(path=str(path.resolve()), size=max(48, min(640, int(spec.get('size', 200)))),
                     x=max(0, min(100, int(spec.get('x', 90)))),
                     y=max(0, min(100, int(spec.get('y', 85)))),
                     opacity=max(10, min(100, int(spec.get('opacity', 100)))))
        movie = QMovie(clean['path'])
        movie.setCacheMode(QMovie.CacheMode.CacheNone)
        movie.setScaledSize(size.scaled(QSize(640, 640), Qt.AspectRatioMode.KeepAspectRatio))
        if not movie.isValid():
            raise ValueError('Цей файл не підтримується як GIF-анімація.')
        movie.finished.connect(movie.start)
        movie.start()
        self.items.append((clean, movie))
        if save:
            self.save()

    def remove(self, index):
        if 0 <= index < len(self.items):
            _, movie = self.items.pop(index)
            movie.stop()
            movie.deleteLater()
            self.save()

    def save(self):
        self.settings.setValue('stickers', json.dumps([spec for spec, _ in self.items]))

    def pause(self, value):
        for _, movie in self.items:
            movie.setPaused(value)

    def draw(self, painter, width, height):
        for spec, movie in self.items:
            pixmap = movie.currentPixmap()
            if pixmap.isNull():
                continue
            size = pixmap.size().scaled(QSize(spec['size'], spec['size']), Qt.AspectRatioMode.KeepAspectRatio)
            w, h = min(width, size.width()), min(height, size.height())
            x, y = (width-w)*spec['x']/100, (height-h)*spec['y']/100
            painter.save()
            painter.setRenderHint(painter.RenderHint.SmoothPixmapTransform)
            painter.setOpacity(spec['opacity']/100)
            painter.drawPixmap(QRectF(x, y, w, h), pixmap, QRectF(pixmap.rect()))
            painter.restore()


class Customization(QDialog):
    def __init__(self, controller):
        super().__init__()
        self.c = controller
        self.process = None
        self.setAcceptDrops(True)
        self._lazy_areas = {}
        self.setWindowTitle('Пори року · Студія кастомізації')
        self.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.svg"))))
        self.resize(880, 720)
        self.setMinimumSize(680, 520)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        self.back_button = QPushButton('‹ Назад')
        self.back_button.clicked.connect(self.go_home)
        self.back_button.hide()
        header.addWidget(self.back_button)
        title = QLabel('Пори року')
        self.section_title = title
        title.setStyleSheet('font-size:23px; font-weight:700; padding:8px;')
        layout.setContentsMargins(20,18,20,18)
        layout.setSpacing(14)
        header.addWidget(title,1)
        self.other_button = QPushButton('Інше ···')
        self.tools_menu = QMenu(self)
        self.other_button.setMenu(self.tools_menu)
        header.addWidget(self.other_button)
        layout.addLayout(header)
        self.shell = QStackedWidget()
        self.home_page = SimpleHome(self.open_section)
        self.shell.addWidget(self.home_page)
        self.workspace = QWidget()
        self.shell.addWidget(self.workspace)
        layout.addWidget(self.shell,1)
        tabs = QTabWidget()
        self.tabs = tabs
        content = QHBoxLayout(self.workspace)
        content.setContentsMargins(0,0,0,0)
        sidebar = QFrame()
        sidebar.setObjectName('Sidebar')
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(10,14,10,12)
        self.nav_search = QLineEdit()
        self.nav_search.setPlaceholderText('Знайти розділ…')
        self.nav_search.setClearButtonEnabled(True)
        side.addWidget(self.nav_search)
        self.navigation = QListWidget()
        self.navigation.setObjectName('Navigation')
        sidebar.setFixedWidth(230)
        self.navigation.setIconSize(QSize(22,22))
        side.addWidget(self.navigation,1)
        self.more_nav = QCheckBox('Ще інструменти')
        self.more_nav.toggled.connect(lambda _:self.filter_navigation(self.nav_search.text()))
        side.addWidget(self.more_nav)
        self.sidebar = sidebar
        sidebar.hide()
        content.addWidget(sidebar)
        content.addWidget(tabs, 1)

        tabs.tabBar().hide()
        tabs.addTab(self.wallpaper_tab(), 'Живі шпалери')
        tabs.addTab(self.stickers_tab(), 'GIF на екрані')
        tabs.addTab(self.effects_tab(), 'Ефекти')
        tabs.addTab(self.glass_tab(), 'Скло')
        tabs.addTab(self.widgets_tab(), 'Віджети')
        self.styles_page = StylesPage(self)
        tabs.insertTab(0, self.styles_page, 'Стилі')
        self.catalog_page = CatalogPage(self)
        tabs.addTab(self.catalog_page, 'GitHub-конфіги')
        self.installer_page = InstallerPage(self)
        tabs.addTab(self.installer_page, 'Застосувати конфіг')
        for key,label,factory in [
            ('theme_library_page','Оформлення KDE',lambda:ThemeLibraryPage(self)),
            ('typography_page','Шрифти й іконки',lambda:TypographyIconsPage(self)),
            ('animations_page','Анімації KDE',lambda:AnimationsPage(self))]:
            placeholder = QWidget()
            placeholder.lazy_factory = factory
            placeholder.lazy_key = key
            tabs.addTab(placeholder,label)
        tabs.addTab(PreferencesPage(self), 'Налаштування')
        placeholder=QWidget()
        placeholder.lazy_factory=lambda:DotlinePage(self)
        placeholder.lazy_key='dotline_page'
        tabs.addTab(placeholder,'Dotline · KDE')
        placeholder=QWidget()
        placeholder.lazy_factory=lambda:WorkshopPage(self)
        placeholder.lazy_key='workshop_page'
        tabs.addTab(placeholder,'Майстерня')
        placeholder=QWidget()
        placeholder.lazy_factory=lambda:PlaybackPage(self)
        placeholder.lazy_key='playback_page'
        tabs.addTab(placeholder,'Екрани та автопауза')
        placeholder=QWidget()
        placeholder.lazy_factory=lambda:HolidayPage(self)
        placeholder.lazy_key='holiday_page'
        tabs.addTab(placeholder,'Святкові сцени')
        placeholder=QWidget()
        placeholder.lazy_factory=lambda:NothingShellPage(self)
        placeholder.lazy_key='nothing_shell_page'
        tabs.addTab(placeholder,'Nothing Shell')
        # Scroll each page independently so controls remain reachable on laptops.
        pages = [(tabs.widget(i), tabs.tabText(i)) for i in range(tabs.count())]
        for _ in pages:
            tabs.removeTab(0)
        for page, name in pages:
            if hasattr(page,'lazy_factory'):
                area = LazyArea(page.lazy_factory)
                self._lazy_areas[page.lazy_key] = area
                page.deleteLater()
            else:
                area = QScrollArea()
                area.setWidgetResizable(True)
                area.setWidget(page)
                area.studio_page = page
            tabs.addTab(area, name)
            self.navigation.addItem(QListWidgetItem(icon(ICONS[name]), name))
        self.nav_search.textChanged.connect(self.filter_navigation)
        self.navigation.currentRowChanged.connect(tabs.setCurrentIndex)
        tabs.currentChanged.connect(self.navigation.setCurrentRow)
        self.navigation.setCurrentRow(0)
        tabs.setCurrentIndex(0)
        tabs.currentChanged.connect(self.reveal_navigation)
        self.filter_navigation('')
        self.tabs.currentChanged.connect(self.show_workspace)
        self.tabs.currentChanged.connect(self.sync_previews)
        for index in range(tabs.count()):
            action=self.tools_menu.addAction(icon(ICONS[tabs.tabText(index)]),'Іконки' if index==9 else tabs.tabText(index))
            action.triggered.connect(lambda checked=False,index=index:self.open_section(index))
        fonts_action=self.tools_menu.addAction('Шрифти')
        fonts_action.triggered.connect(self.open_fonts)
        self.shell.setCurrentIndex(0)
        self.status = QLabel('')
        self.status.setObjectName('Subtitle')
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        footer = QHBoxLayout()
        footer.addWidget(self.status,1)
        close = QPushButton('Готово')
        close.clicked.connect(self.hide)
        footer.addWidget(close)
        layout.addLayout(footer)

    def open_section(self,index):
        self.nav_search.clear()
        self.navigation.setCurrentRow(index)
        self.show_workspace(index)
        if index==9:
            page=self.typography_page
            page.asset_tabs.setCurrentIndex(1)
            page.asset_tabs.tabBar().hide()
            page.heading.hide()
            self.section_title.setText('Іконки')
        self.sync_previews()

    def open_fonts(self):
        self.open_section(9)
        self.typography_page.asset_tabs.setCurrentIndex(0)
        self.section_title.setText('Шрифти')

    def show_workspace(self,index):
        self.shell.setCurrentWidget(self.workspace)
        self.back_button.show()
        self.section_title.setText({0:'Стиль',1:'Шпалери',9:'Іконки та шрифти'}.get(index,self.tabs.tabText(index)))

    def go_home(self):
        self.shell.setCurrentWidget(self.home_page)
        self.back_button.hide()
        self.section_title.setText('Пори року')
        self.status.clear()
        self.sync_previews()

    @property
    def nothing_shell_page(self):return self._lazy_areas['nothing_shell_page'].ensure()

    @property
    def holiday_page(self):return self._lazy_areas['holiday_page'].ensure()

    @property
    def playback_page(self):return self._lazy_areas['playback_page'].ensure()

    @property
    def workshop_page(self):return self._lazy_areas['workshop_page'].ensure()

    @property
    def dotline_page(self):return self._lazy_areas['dotline_page'].ensure()

    @property
    def theme_library_page(self):return self._lazy_areas['theme_library_page'].ensure()

    @property
    def typography_page(self):return self._lazy_areas['typography_page'].ensure()

    @property
    def animations_page(self):return self._lazy_areas['animations_page'].ensure()

    def reveal_navigation(self,index):
        if not self.nav_search.text() and index not in {0,1,8,9,11}:
            self.more_nav.setChecked(True)

    def filter_navigation(self, text):
        query = text.strip().casefold()
        for row in range(self.navigation.count()):
            item = self.navigation.item(row)
            visible = query in item.text().casefold() if query else self.more_nav.isChecked() or row in {0,1,8,9,11}
            item.setHidden(not visible)

    def sync_previews(self, *_):
        current = self.tabs.currentWidget()
        if isinstance(current,LazyArea):current.ensure()
        active = getattr(current, 'studio_page', current)
        if self.tabs.currentIndex()==1 and self.workspace.isVisible():self.ensure_wallpaper_preview()
        if self.preview and self.preview.rootObject():
            self.preview.rootObject().setProperty('paused',
                not (self.isVisible() and active is self.preview.parentWidget() and self.preview.isVisible()))
        styles_page = getattr(self, 'styles_page', None)
        if styles_page and styles_page.preview and styles_page.preview.rootObject():
            styles_page.preview.rootObject().setProperty('paused',
                not (self.isVisible() and active is styles_page and styles_page.preview.isVisible()))

    def hideEvent(self, event):
        self.sync_previews()
        super().hideEvent(event)

    def showEvent(self, event):
        self.sync_previews()
        super().showEvent(event)

    def note(self, text):
        self.status.setText(text)

    @staticmethod
    def slider(form, label, low, high, value, handler):
        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 0, 0, 0)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(low, high)
        slider.setValue(value)
        number = QLabel(str(value))
        number.setMinimumWidth(34)
        slider.valueChanged.connect(lambda v: (number.setText(str(v)), handler(v)))
        box.addWidget(slider)
        box.addWidget(number)
        form.addRow(label, row)
        return slider

    def wallpaper_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        desc = QLabel('Шпалери: готові анімації, власне зображення або відео.')
        desc.setWordWrap(True)
        layout.addWidget(desc)
        self.preview = None
        catalog_button=QPushButton('Знайти красиві шпалери ↗')
        catalog_menu=QMenu(catalog_button)
        for label,url in [('Фото','https://www.pexels.com/discover/wallpapers/'),('Відео для живого фону','https://www.pexels.com/search/videos/nature/')]:
            action=catalog_menu.addAction(label)
            action.triggered.connect(lambda checked=False,url=url:QDesktopServices.openUrl(QUrl(url)))
        catalog_button.setMenu(catalog_menu)
        layout.addWidget(catalog_button)
        self.wall_target=QComboBox()
        self.wall_target.addItem('На всіх екранах',None)
        for screen in self.c.app.screens():self.wall_target.addItem('Тільки '+screen.name(),screen.name())
        layout.addWidget(self.wall_target)
        self.wall_preview_layout = layout
        form = QFormLayout()
        layout.addLayout(form)
        self.scene = QComboBox()
        for name, mode in SCENES:
            self.scene.addItem(name, mode)
        index = self.scene.findData(self.c.settings.value('wallpaper_scene', 'aurora'))
        self.scene.setCurrentIndex(max(0, index))
        form.addRow('Готовий фон', self.scene)
        self.scene.currentIndexChanged.connect(self.update_preview)
        self.update_preview()
        self.source = str(self.c.settings.value('wallpaper_source', ''))
        self.source_label = QLabel('Збережена черга' if self.scene.currentData()=='playlist' else Path(self.source).name if self.source else 'Файл ще не вибрано')
        self.source_label.setWordWrap(True)
        form.addRow('Власний файл', self.source_label)
        self.file_preview = QLabel()
        self.file_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.file_preview.hide()
        layout.addWidget(self.file_preview)
        choose = QPushButton('Обрати завантажене фото або відео…')
        choose.clicked.connect(self.choose_wallpaper)
        form.addRow('', choose)
        advanced=QWidget()
        advanced_layout=QVBoxLayout(advanced)
        speed_form=QFormLayout();advanced_layout.addLayout(speed_form)
        self.wall_speed = self.slider(speed_form, 'Швидкість, %', 25, 200,
            int(float(self.c.settings.value('wallpaper_speed', 1))*100), lambda _: None)
        apply = QPushButton('Застосувати шпалери')
        apply.setProperty('role','primary')
        apply.clicked.connect(self.apply_wallpaper)
        layout.addWidget(apply)
        restore = QPushButton('Повернути попередні шпалери')
        restore.clicked.connect(self.restore_wallpaper)
        advanced_layout.addWidget(restore)
        self.wall_paused = self.c.settings.value('wallpaper_paused', False, type=bool)
        self.wall_pause = QPushButton('Продовжити живі шпалери' if self.wall_paused else 'Призупинити живі шпалери')
        self.wall_pause.clicked.connect(self.pause_wallpaper)
        advanced_layout.addWidget(self.wall_pause)
        tip = QLabel('Живі шпалери працюють у KDE Plasma 6 навіть після виходу з цієї програмки. Швидкість GIF визначає сам файл.')
        tip.setWordWrap(True)
        advanced_layout.addWidget(tip)
        self.playlist_minutes=QSpinBox()
        self.playlist_minutes.setRange(1,1440)
        self.playlist_minutes.setValue(int(self.c.settings.value('playlist_minutes',10)))
        if self.scene.currentData()=='playlist':
            try:self.playlist_minutes.setValue(parse_playlist(self.source)['minutes'])
            except ValueError:pass
        speed_form.addRow('Черга: інтервал, хв',self.playlist_minutes)
        queue=QPushButton('Зібрати чергу шпалер…')
        queue.clicked.connect(self.choose_playlist)
        advanced_layout.addWidget(queue)
        palette=QPushButton('Підібрати колір ефектів із фото')
        palette.clicked.connect(self.match_photo_color)
        advanced_layout.addWidget(palette)
        undo_color=QPushButton('Повернути колір ефектів')
        undo_color.clicked.connect(self.undo_photo_color)
        advanced_layout.addWidget(undo_color)
        note=QLabel('Можна перетягнути фото або відео просто у вікно. Файл буде підготовлено; застосування — окремою кнопкою. День: 06–18, вечір: 18–22, ніч: 22–06 за місцевим часом.')
        note.setWordWrap(True)
        advanced_layout.addWidget(note)
        more=QPushButton('Налаштування шпалер');more.setCheckable(True)
        layout.addWidget(more);layout.addWidget(advanced);advanced.hide()
        more.toggled.connect(advanced.setVisible)
        self.wall_target.currentIndexChanged.connect(self.wall_target_changed)
        self.c.app.screenAdded.connect(self.refresh_wall_targets)
        self.c.app.screenRemoved.connect(self.refresh_wall_targets)
        layout.addStretch()
        return page

    def refresh_wall_targets(self,*_):
        selected=self.wall_target.currentData()
        self.wall_target.blockSignals(True);self.wall_target.clear();self.wall_target.addItem('На всіх екранах',None)
        for screen in self.c.app.screens():self.wall_target.addItem('Тільки '+screen.name(),screen.name())
        index=self.wall_target.findData(selected)
        if selected is not None and index<0:
            self.wall_target.addItem('Від’єднано: '+selected,selected)
            index=self.wall_target.count()-1
        self.wall_target.setCurrentIndex(max(0,index));self.wall_target.blockSignals(False)
        self.wall_target_changed()

    def wall_target_changed(self,*_):
        self.wall_paused=self.c.monitors.paused(self.wall_target.currentData())
        self.wall_pause.setText('Продовжити живі шпалери' if self.wall_paused else 'Призупинити живі шпалери')

    def wallpaper_target(self):
        name=self.wall_target.currentData()
        if name is None:return None
        for screen in self.c.app.screens():
            if screen.name()==name:
                r=screen.geometry()
                return {'name':name,'geometry':[r.x(),r.y(),r.width(),r.height()]}
        raise ValueError('Цей екран від’єднано. Онови список.')

    def restore_wallpaper(self):
        try:script=wallpaper_script('',restore=True,target=self.wallpaper_target())
        except ValueError as exc:self.note(str(exc));return
        self.run_plasma(script,'Попередні шпалери повернуто.')

    def ensure_wallpaper_preview(self):
        if self.preview is not None:return
        from PySide6.QtQuickWidgets import QQuickWidget
        self.preview=QQuickWidget()
        self.preview.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.preview.setFixedHeight(150)
        self.preview.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name('wallpaper')/'contents/ui/Scene.qml')))
        self.wall_preview_layout.insertWidget(1,self.preview)
        self.update_preview()

    def update_preview(self, *_):
        mode=self.scene.currentData()
        if self.preview and self.preview.rootObject():
            self.preview.setVisible(mode not in ('gif','video','image','playlist'))
            self.preview.rootObject().setProperty('mode',day_scene(datetime.now().hour) if mode=='daycycle' else mode)
            self.preview.rootObject().setProperty('paused',not self.preview.isVisible() or not self.isVisible())
        if hasattr(self,'file_preview'):
            self.file_preview.clear()
            self.file_preview.hide()
            try:has_image=mode=='image' and Path(self.source).is_file()
            except OSError:has_image=False
            if has_image:
                reader=QImageReader(self.source)
                size=reader.size()
                if size.width()>0 and size.height()>0 and size.width()*size.height()<=24_000_000:
                    reader.setScaledSize(size.scaled(580,150,Qt.AspectRatioMode.KeepAspectRatio))
                    pix=QPixmap.fromImage(reader.read())
                    if not pix.isNull():
                        self.file_preview.setPixmap(pix)
                        self.file_preview.show()

    def choose_wallpaper(self):
        downloads=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        name,_=QFileDialog.getOpenFileName(self,'Обрати шпалери',downloads or str(Path.home()),
            'Фото та відео (*.jpg *.jpeg *.png *.webp *.bmp *.gif *.mp4 *.webm *.mkv *.mov)')
        if name:self.use_wallpaper_file(name)

    def use_wallpaper_file(self,name):
        try:
            kind=wallpaper_kind(name)
            self.source=str(Path(name).absolute())
            self.source_label.setText(Path(name).name)
            self.scene.setCurrentIndex(self.scene.findData(kind))
            self.update_preview()
            self.note('Файл готовий. Натисни «Застосувати шпалери».')
            return True
        except ValueError as exc:self.note(str(exc));return False

    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile() and Path(urls[0].toLocalFile()).suffix.lower() in IMAGES|VIDEOS|{'.gif'}:
            event.acceptProposedAction()
        else:event.ignore()

    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)!=1 or not urls[0].isLocalFile():event.ignore();return
        if self.use_wallpaper_file(urls[0].toLocalFile()):
            self.open_section(1)
            event.acceptProposedAction()
        else:event.ignore()

    def choose_playlist(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Черга: до 20 фото або відео',str(Path.home()),
            'Фото та відео (*.jpg *.jpeg *.png *.webp *.bmp *.gif *.mp4 *.webm *.mkv *.mov)')
        if not paths:return
        try:
            self.source=build_playlist(paths,self.playlist_minutes.value())
            count=len(parse_playlist(self.source)['items'])
            self.scene.setCurrentIndex(self.scene.findData('playlist'))
            self.source_label.setText(f'Черга: {count} файлів')
            self.update_preview()
            self.note('Черга готова. Натисни «Застосувати шпалери».')
        except ValueError as exc:self.note(str(exc))

    def match_photo_color(self):
        filename=self.source if self.scene.currentData() in ('image','gif') else ''
        if not filename:
            filename,_=QFileDialog.getOpenFileName(self,'Вибрати фото для кольору',str(Path.home()),'Фото (*.jpg *.jpeg *.png *.webp *.bmp *.gif)')
        if not filename:return
        try:
            color=accent_from_image(filename)
            if not self.c.settings.contains('auto_tint_before'):self.c.settings.setValue('auto_tint_before',self.c.tint)
            self.change_effect('tint',color)
            self.note('Колір '+color+' застосовано до сезонних ефектів. Кольори KDE не змінювалися.')
        except ValueError as exc:self.note(str(exc))

    def undo_photo_color(self):
        if not self.c.settings.contains('auto_tint_before'):self.note('Спочатку підбери колір із фотографії.');return
        self.change_effect('tint',str(self.c.settings.value('auto_tint_before','')))
        self.c.settings.remove('auto_tint_before')
        self.note('Попередній колір ефектів повернуто.')

    def apply_wallpaper(self):
        mode = self.scene.currentData()
        try:target=self.wallpaper_target()
        except ValueError as exc:self.note(str(exc));return
        if mode in ('gif','video','image'):
            try:
                if wallpaper_kind(self.source)!=mode:raise ValueError('Вибраний файл не відповідає типу шпалер. Вибери файл знову.')
            except ValueError as exc:self.note(str(exc));return
        if mode=='playlist':
            try:
                queue=parse_playlist(self.source,check_files=True)
                queue['minutes']=self.playlist_minutes.value()
                self.source=json.dumps(queue,ensure_ascii=False)
                self.c.settings.setValue('playlist_minutes',queue['minutes'])
            except ValueError as exc:self.note(str(exc));return
        speed = self.wall_speed.value()/100
        self.c.settings.setValue('wallpaper_scene', mode)
        self.c.settings.setValue('wallpaper_source', self.source)
        self.c.settings.setValue('wallpaper_speed', speed)
        source = self.source if mode=='playlist' else QUrl.fromLocalFile(self.source).toString() if mode in ('gif', 'video', 'image') else ''
        # Install/update our own wallpaper package, never overwrite another plugin.
        dest = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)) / 'plasma/wallpapers' / PLUGIN
        try:
            shutil.copytree(Path(__file__).with_name('wallpaper'), dest, dirs_exist_ok=True)
        except OSError as exc:
            self.note(f'Не вдалося встановити шпалери: {exc}')
            return
        def applied():
            self.wall_paused = False
            self.c.monitors.set_paused(target['name'] if target else None,False)
            self.wall_pause.setText('Призупинити живі шпалери')
            if self.c.autoplay.active:self.c.autoplay.sync_wallpaper()
        self.run_plasma(wallpaper_script(mode, source, speed, target=target), 'Шпалери застосовано. Якщо відео не відтворюється, спробуй MP4 (H.264) або GIF.', applied)

    def pause_wallpaper(self):
        value = not self.wall_paused
        try:target=self.wallpaper_target()
        except ValueError as exc:self.note(str(exc));return
        def done():
            self.wall_paused = value
            self.c.monitors.set_paused(target['name'] if target else None,value)
            self.wall_pause.setText('Продовжити живі шпалери' if value else 'Призупинити живі шпалери')
        self.run_plasma(wallpaper_script('', paused=value,target=target), 'Живі шпалери на паузі.' if value else 'Живі шпалери продовжено.', done)

    def run_plasma(self, script, success, callback=None):
        if self.process is not None:
            self.note('Зачекай, попередня зміна ще застосовується.')
            return
        executable = shutil.which('qdbus6') or shutil.which('qdbus')
        if not executable:
            self.note('Потрібен KDE Plasma та qdbus6. GIF і сезонні ефекти доступні окремо.')
            return
        process = QProcess(self)
        self.process = process
        self.note('Застосовую…')
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        def finish(*_):
            if self.process is not process:
                return
            output = bytes(process.readAllStandardOutput()).decode(errors='replace').strip()
            okay = process.exitStatus() == QProcess.ExitStatus.NormalExit and process.exitCode() == 0 and 'SEASONAL_OK' in output
            if okay:
                self.note(success)
                if callback:
                    callback()
            else:
                self.note('KDE не застосував зміну: ' + (output or process.errorString())[:280])
            self.process = None
            process.deleteLater()
        process.finished.connect(finish)
        process.errorOccurred.connect(lambda error: finish() if error == QProcess.ProcessError.FailedToStart else None)
        process.start(executable, ['org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript', script])

    def stickers_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        tip = QLabel('До 8 GIF поверх екрана. Кліки проходять крізь них.\nПозиція задається повзунками: 0 — ліворуч / угорі, 100 — праворуч / унизу.')
        tip.setWordWrap(True)
        layout.addWidget(tip)
        self.list = QListWidget()
        self.list.setMaximumHeight(140)
        layout.addWidget(self.list)
        buttons = QHBoxLayout()
        add = QPushButton('Додати GIF…')
        add.clicked.connect(self.add_sticker)
        remove = QPushButton('Прибрати вибрану')
        remove.clicked.connect(self.remove_sticker)
        buttons.addWidget(add)
        buttons.addWidget(remove)
        layout.addLayout(buttons)
        form = QFormLayout()
        layout.addLayout(form)
        self.sticker_sliders = {}
        for key, label, low, high, value in [('size', 'Розмір, px', 48, 640, 200),
                ('x', 'Позиція X, %', 0, 100, 90), ('y', 'Позиція Y, %', 0, 100, 85),
                ('opacity', 'Непрозорість, %', 10, 100, 100)]:
            self.sticker_sliders[key] = self.slider(form, label, low, high, value,
                    lambda v, key=key: self.edit_sticker(key, v))
        self.list.currentRowChanged.connect(self.select_sticker)
        self.refresh_stickers()
        layout.addStretch()
        return page

    def refresh_stickers(self, selected=0):
        self.list.clear()
        for spec, _ in self.c.stickers.items:
            self.list.addItem(Path(spec['path']).name)
        self.list.setCurrentRow(min(selected, self.list.count()-1))
        self.select_sticker(self.list.currentRow())

    def select_sticker(self, index):
        valid = 0 <= index < len(self.c.stickers.items)
        for key, slider in self.sticker_sliders.items():
            slider.setEnabled(valid)
            if valid:
                slider.blockSignals(True)
                slider.setValue(self.c.stickers.items[index][0][key])
                slider.blockSignals(False)
                # Update the numeric label without writing back the other fields.
                slider.parentWidget().layout().itemAt(1).widget().setText(str(slider.value()))

    def add_sticker(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Додати GIF на екран', str(Path.home()), 'GIF (*.gif)')
        if path:
            try:
                self.c.stickers.add({'path': path})
                self.c.stickers.pause(self.c.paused)
                self.refresh_stickers(len(self.c.stickers.items)-1)
                self.note('GIF додано. Розмісти його повзунками.')
            except (OSError, ValueError) as exc:
                self.note(str(exc))

    def remove_sticker(self):
        self.c.stickers.remove(self.list.currentRow())
        self.refresh_stickers()

    def edit_sticker(self, key, value):
        index = self.list.currentRow()
        if 0 <= index < len(self.c.stickers.items):
            self.c.stickers.items[index][0][key] = value
            self.c.stickers.save()

    def effects_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        enabled = QCheckBox('Показувати сезонні частинки')
        from main import LABELS
        self.effect_selector = QComboBox()
        for key, label in LABELS.items():
            self.effect_selector.addItem(label, key)
        self.effect_selector.setCurrentIndex(max(0, self.effect_selector.findData(self.c.mode)))
        self.effect_selector.currentIndexChanged.connect(lambda _: self.c.set_mode(self.effect_selector.currentData()))
        form.addRow('Ефект', self.effect_selector)
        self.particle_toggle = enabled
        enabled.setChecked(self.c.effects_enabled)
        enabled.toggled.connect(lambda value: self.change_effect('effects_enabled', value))
        form.addRow(enabled)
        fps = QComboBox()
        for value in (15, 20, 30, 60):
            fps.addItem(f'{value} FPS', value)
        fps.setCurrentIndex(max(0, fps.findData(self.c.fps)))
        fps.currentIndexChanged.connect(lambda _: self.c.set_fps(fps.currentData()))
        form.addRow('Плавність', fps)
        self.particle_speed = self.slider(form, 'Швидкість, %', 20, 250, int(self.c.speed*100),
                    lambda value: self.change_effect('speed', value/100))
        self.particle_opacity = self.slider(form, 'Непрозорість, %', 10, 100, int(self.c.effect_opacity*100),
                    lambda value: self.change_effect('effect_opacity', value/100))
        self.particle_density = self.slider(form, 'Кількість, %', 25, 300, int(self.c.density*100),
                    lambda value: self.c.set_density(value/100))
        tint = QPushButton('Вибрати власний колір…')
        tint.clicked.connect(self.choose_tint)
        form.addRow('Колір частинок', tint)
        reset = QPushButton('Природні кольори сезону')
        reset.clicked.connect(lambda: self.change_effect('tint', ''))
        form.addRow('', reset)
        return page

    def change_effect(self, key, value):
        setattr(self.c, key, value)
        self.c.settings.setValue(key, value)

    def choose_tint(self):
        color = QColorDialog.getColor(QColor(self.c.tint or '#a8ddff'), self, 'Колір частинок')
        if color.isValid():
            self.change_effect('tint', color.name())

    def glass_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel('Скляний стиль для вікон KDE')
        title.setStyleSheet('font-size:21px; font-weight:700; color:#b9eaff; padding:10px 0;')
        layout.addWidget(title)
        desc = QLabel('Напівпрозорі вікна, м’яке розмиття та пружні анімації.\nНалаштування застосовуються кнопкою нижче.')
        desc.setWordWrap(True)
        layout.addWidget(desc)
        form = QFormLayout()
        layout.addLayout(form)
        presets = QComboBox()
        presets.addItems(['Власні налаштування', 'Легке скло · краще для читання', 'Матове скло', 'Кришталеве скло · більше прозорості'])
        form.addRow('Пресет', presets)
        self.glass_active = self.slider(form, 'Активне вікно, %', 65, 100,
            int(self.c.settings.value('glass_active', 94)), lambda _: None)
        self.glass_inactive = self.slider(form, 'Фонові вікна, %', 65, 100,
            int(self.c.settings.value('glass_inactive', 86)), lambda _: None)
        self.glass_blur = self.slider(form, 'Сила розмиття', 1, 15,
            int(self.c.settings.value('glass_blur', 10)), lambda _: None)
        def preset(index):
            values = {1: (97, 93, 6), 2: (94, 86, 14), 3: (86, 76, 8)}.get(index)
            if values:
                for slider, value in zip([self.glass_active, self.glass_inactive, self.glass_blur], values):
                    slider.setValue(value)
        presets.currentIndexChanged.connect(preset)
        self.glass_wobble = QCheckBox('Пружні вікна під час перетягування')
        self.glass_wobble.setChecked(self.c.settings.value('glass_wobble', True, type=bool))
        self.glass_lamp = QCheckBox('Згортання «чарівна лампа»')
        self.glass_lamp.setChecked(self.c.settings.value('glass_lamp', True, type=bool))
        layout.addWidget(self.glass_wobble)
        layout.addWidget(self.glass_lamp)
        apply = QPushButton('Увімкнути / оновити скляний стиль')
        apply.clicked.connect(self.apply_glass)
        layout.addWidget(apply)
        restore = QPushButton('Вимкнути скло й повернути попередні налаштування')
        restore.clicked.connect(lambda: self.glass_operation(restore=True))
        layout.addWidget(restore)
        limit = QLabel('Прозорість зачіпає також текст і зображення. Розмиття працює там, де його підтримує програма. Повноекранні вікна, панелі та робочий стіл не стають прозорими. Викривлення фону як в Apple Liquid Glass тут немає.')
        limit.setWordWrap(True)
        limit.setStyleSheet('color:#b6c7dc; padding-top:12px;')
        layout.addWidget(limit)
        layout.addStretch()
        return page

    def apply_glass(self):
        self.glass_operation()

    def glass_operation(self, restore=False):
        self.note('Застосовую налаштування KWin…')
        callback = lambda okay, message: self.note(message)
        if restore:
            self.c.glass.restore(callback)
            return
        values = dict(active=self.glass_active.value(), inactive=self.glass_inactive.value(),
                      blur=self.glass_blur.value(), wobble=self.glass_wobble.isChecked(),
                      lamp=self.glass_lamp.isChecked())
        for key, value in values.items():
            self.c.settings.setValue('glass_'+key, value)
        self.c.glass.apply(values, callback)

    def widgets_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel('Годинник і маленький помічник для фокусу')
        title.setWordWrap(True)
        title.setStyleSheet('font-size:21px; font-weight:700; color:#b9eaff;')
        layout.addWidget(title)
        widgets = self.c.widgets
        form = QFormLayout()
        layout.addLayout(form)
        enabled = QCheckBox('Годинник та дата на екрані')
        self.widget_toggle = enabled
        enabled.setChecked(widgets.enabled)
        enabled.toggled.connect(lambda value: widgets.configure('enabled', value))
        form.addRow(enabled)
        style = QComboBox()
        for label, key in [('Темне скло', 'glass'), ('Неоновий контур', 'neon'), ('Мінімалізм', 'minimal'), ('Dotline · крапки', 'dotline')]:
            style.addItem(label, key)
        style.setCurrentIndex(max(0, style.findData(widgets.style)))
        style.currentIndexChanged.connect(lambda _: widgets.configure('style', style.currentData()))
        self.widget_style = style
        form.addRow('Стиль', style)
        seconds = QCheckBox('Показувати секунди')
        self.widget_seconds = seconds
        seconds.setChecked(widgets.seconds)
        seconds.toggled.connect(lambda value: widgets.configure('seconds', value))
        form.addRow(seconds)
        self.widget_controls = {}
        for key, label, low, high, value, factor in [
            ('x', 'Позиція X, %', 0, 100, widgets.x, 1),
            ('y', 'Позиція Y, %', 0, 100, widgets.y, 1),
            ('scale', 'Масштаб, %', 60, 160, int(widgets.scale*100), 100),
            ('opacity', 'Непрозорість, %', 20, 100, int(widgets.opacity*100), 100)]:
            self.widget_controls[key] = self.slider(form, label, low, high, value,
                lambda value, key=key, factor=factor: widgets.configure(key, value/factor))
        layout.addWidget(QLabel('Таймер фокусу — без автоматичного запуску наступного циклу'))
        buttons = QHBoxLayout()
        focus = QPushButton('Фокус · 25 хв')
        focus.clicked.connect(lambda: widgets.focus.start(25))
        pause = QPushButton('Пауза / далі')
        pause.clicked.connect(widgets.focus.toggle_pause)
        rest = QPushButton('Перерва · 5 хв')
        rest.clicked.connect(lambda: widgets.focus.start(5, 'break'))
        for button in [focus, pause, rest]:
            buttons.addWidget(button)
        layout.addLayout(buttons)
        stop = QPushButton('Прибрати таймер')
        stop.clicked.connect(widgets.focus.reset)
        layout.addWidget(stop)
        note = QLabel('Віджети пропускають кліки та повторюються на моніторах. Завершення таймера супроводжується сповіщенням. Пауза оверлею приховує віджет, але не зупиняє таймер — для нього є своя пауза. Таймер не відновлюється після виходу з програми.')
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch()
        return page

    def refresh_appearance_controls(self):
        self.effect_selector.setCurrentIndex(max(0, self.effect_selector.findData(self.c.mode)))
        self.particle_toggle.setChecked(self.c.effects_enabled)
        self.particle_speed.setValue(round(self.c.speed*100))
        self.particle_opacity.setValue(round(self.c.effect_opacity*100))
        self.particle_density.setValue(round(self.c.density*100))
        self.widget_toggle.setChecked(self.c.widgets.enabled)
        self.widget_style.setCurrentIndex(max(0, self.widget_style.findData(self.c.widgets.style)))
        self.widget_seconds.setChecked(self.c.widgets.seconds)
        for key, control in self.widget_controls.items():
            value = getattr(self.c.widgets, key)
            control.setValue(round(value*100 if key in ('scale', 'opacity') else value))
        self.source = str(self.c.settings.value('wallpaper_source', ''))
        self.scene.setCurrentIndex(max(0, self.scene.findData(self.c.settings.value('wallpaper_scene', 'aurora'))))
        if self.scene.currentData()=='playlist':
            try:
                data=parse_playlist(self.source)
                self.playlist_minutes.setValue(data['minutes'])
                self.source_label.setText(f"Черга: {len(data['items'])} файлів")
            except ValueError:self.source_label.setText('Потрібно зібрати чергу знову')
        else:self.source_label.setText(Path(self.source).name if self.source else 'Файл ще не вибрано')
        self.update_preview()
        self.wall_speed.setValue(round(float(self.c.settings.value('wallpaper_speed', 1))*100))
