"""Native KDE themes, typography, icon packs, and a KWin animation workbench."""
import json
import math
import shutil
import sys
import time
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QProcess, QSize, QRectF
from PySide6.QtGui import QIcon, QFont, QFontDatabase, QRawFont, QPainter, QColor, QPen
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QComboBox,
    QPushButton,QListWidget,QFontComboBox,QSpinBox,QLineEdit,QFileDialog,QGridLayout,
    QCheckBox,QTabWidget)
from appearance_assets import installed_icons, installed_themes, theme_icon, import_font
from kde_appearance import EFFECTS,FONT_KEYS
from installer_page import terminal_command
from ui_icons import icon


def show_page(panel,page):
    if hasattr(panel,"nav_search"):panel.nav_search.clear()
    for i in range(panel.tabs.count()):
        if getattr(panel.tabs.widget(i),'studio_page',None) is page:
            panel.navigation.setCurrentRow(i)
            return


def choose_catalog(panel,project,install=False):
    catalog=panel.catalog_page
    catalog.only_favorites.setChecked(False)
    catalog.filter.setCurrentIndex(2)
    if hasattr(catalog,'category'):catalog.category.setCurrentIndex(0)
    catalog.search.clear()
    for row,item in enumerate(catalog.visible_items):
        if item['id']==project:
            catalog.list.setCurrentRow(row)
            break
    if install:
        if panel.installer_page.choose(project):show_page(panel,panel.installer_page)
    else:show_page(panel,catalog)


def result(panel):
    return lambda okay,message:panel.note(message)


class ThemeLibraryPage(QWidget):
    def __init__(self,panel):
        super().__init__()
        self.panel=panel
        self.backend=panel.c.appearance
        self.entries=[e for e in panel.catalog_page.items if e['kind']=='Тема']
        layout=QVBoxLayout(self)
        heading=QLabel('Бібліотека оформлення KDE')
        heading.setStyleSheet('font-size:25px; font-weight:700;')
        layout.addWidget(heading)
        info=QLabel('Перевірена добірка відомих родин тем. Статус Plasma 6 визначено за джерелами автора, а не за самим виглядом скриншота. Результат також залежить від установлених компонентів.')
        info.setWordWrap(True)
        layout.addWidget(info)
        self.list=QListWidget()
        self.list.setFixedHeight(210)
        for item in self.entries:
            status='Класична / потребує порту' if item.get('compatibility')=='legacy' else 'Є адаптер Plasma'
            self.list.addItem(item['name']+' · '+status)
        self.list.currentRowChanged.connect(self.select)
        layout.addWidget(self.list)
        self.description=QLabel()
        self.description.setWordWrap(True)
        layout.addWidget(self.description)
        buttons=QHBoxLayout()
        preview=QPushButton('Скриншоти та аналіз')
        preview.setIcon(icon('image'))
        preview.clicked.connect(lambda:self.open(False))
        self.install=QPushButton('Установити цю тему…')
        self.install.setProperty('role','primary')
        self.install.setIcon(icon('download'))
        self.install.clicked.connect(lambda:self.open(True))
        buttons.addWidget(preview)
        buttons.addWidget(self.install)
        layout.addLayout(buttons)
        layout.addWidget(QLabel('Уже встановлені глобальні теми, включно з Breeze'))
        self.installed=QComboBox()
        layout.addWidget(self.installed)
        native=QHBoxLayout()
        refresh=QPushButton('Оновити список')
        refresh.clicked.connect(self.refresh)
        apply=QPushButton('Застосувати встановлену тему')
        apply.clicked.connect(lambda:self.backend.apply_theme(self.installed.currentData(),self.inventory,result(panel)))
        native.addWidget(refresh)
        native.addWidget(apply)
        layout.addLayout(native)
        undo=QPushButton('Повернути попередні параметри теми')
        undo.clicked.connect(lambda:self.backend.restore('theme',result(panel)))
        layout.addWidget(undo)
        note=QLabel('Повернення стосується збережених параметрів оформлення. Для повного файлового відкату встановленої GitHub-теми користуйся історією майстра.')
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch()
        self.refresh()
        self.list.setCurrentRow(0)

    def select(self,index):
        if not 0<=index<len(self.entries):return
        item=self.entries[index]
        self.description.setText(item['description']+'\n'+item['requirements'])
        from install_core import available_route
        self.install.setEnabled(available_route(item) is not None)

    def open(self,install):
        index=self.list.currentRow()
        if 0<=index<len(self.entries):choose_catalog(self.panel,self.entries[index]['id'],install)

    def refresh(self):
        self.inventory=installed_themes()
        self.installed.clear()
        for key,value in self.inventory.items():self.installed.addItem(value['name'],key)


class TypographyIconsPage(QWidget):
    def __init__(self,panel):
        super().__init__()
        self.panel=panel
        self.backend=panel.c.appearance
        self.library=json.loads(Path(__file__).with_name('appearance_library.json').read_text())
        self.worker=QProcess(self)
        self.worker.finished.connect(self.imported_icons)
        self.worker.errorOccurred.connect(lambda error:panel.note(self.worker.errorString()) if error==QProcess.ProcessError.FailedToStart else None)
        layout=QVBoxLayout(self)
        heading=QLabel('Шрифти та набори іконок')
        self.heading=heading
        heading.setStyleSheet('font-size:25px; font-weight:700;')
        layout.addWidget(heading)
        tabs=QTabWidget()
        self.asset_tabs=tabs
        tabs.addTab(self.font_page(),'Шрифти')
        tabs.addTab(self.icon_page(),'Іконки')
        layout.addWidget(tabs)

    def font_page(self):
        page=QWidget()
        layout=QVBoxLayout(page)
        self.font_recs=QComboBox()
        for entry in self.library['fonts']:self.font_recs.addItem(entry['family'],entry['id'])
        layout.addWidget(self.font_recs)
        self.font_description=QLabel()
        self.font_description.setWordWrap(True)
        layout.addWidget(self.font_description)
        row=QHBoxLayout()
        install=QPushButton('Установити рекомендований шрифт (Arch)…')
        install.clicked.connect(self.install_font)
        refresh=QPushButton('Оновити')
        refresh.clicked.connect(self.refresh_fonts)
        row.addWidget(install)
        row.addWidget(refresh)
        layout.addLayout(row)
        form=QFormLayout()
        layout.addLayout(form)
        self.family=QFontComboBox()
        self.family.setCurrentFont(QFont('Noto Sans'))
        self.size=QSpinBox();self.size.setRange(8,22);self.size.setValue(10)
        self.mono=QFontComboBox();self.mono.setFontFilters(QFontComboBox.FontFilter.MonospacedFonts)
        self.mono.setCurrentFont(QFont('JetBrains Mono'))
        form.addRow('Інтерфейс',self.family)
        form.addRow('Розмір, pt',self.size)
        form.addRow('Моноширинний',self.mono)
        self.sample_text=QLineEdit('Привіт, світе! Гарний робочий стіл · Aa Бб 012345')
        layout.addWidget(self.sample_text)
        self.sample=QLabel();self.sample.setWordWrap(True);self.sample.setTextFormat(Qt.TextFormat.PlainText)
        self.sample.setMinimumHeight(115)
        layout.addWidget(self.sample)
        self.glyphs=QLabel();self.glyphs.setWordWrap(True)
        layout.addWidget(self.glyphs)
        self.family.currentFontChanged.connect(self.preview_font)
        self.size.valueChanged.connect(self.preview_font)
        self.sample_text.textChanged.connect(self.preview_font)
        self.font_recs.currentIndexChanged.connect(self.font_recommendation)
        self.font_recommendation()
        apply=QPushButton('Застосувати ці шрифти')
        apply.setProperty('role','primary')
        apply.setIcon(icon('type'))
        apply.clicked.connect(self.apply_fonts)
        layout.addWidget(apply)
        actions=QHBoxLayout()
        local=QPushButton('Імпортувати TTF / OTF / TTC…')
        local.clicked.connect(self.import_font_file)
        undo=QPushButton('Повернути попередні шрифти')
        undo.clicked.connect(lambda:self.backend.restore('fonts',result(self.panel)))
        actions.addWidget(local);actions.addWidget(undo)
        layout.addLayout(actions)
        note=QLabel('Деякі програми мають власні налаштування шрифтів. Після застосування може знадобитися їх повторний запуск. Імпорт установлює шрифт лише для твого користувача.')
        note.setWordWrap(True);layout.addWidget(note)
        layout.addStretch()
        return page

    def font_recommendation(self,*_):
        entry=self.library['fonts'][self.font_recs.currentIndex()]
        present=entry['family'] in QFontDatabase.families()
        self.font_description.setText(entry['description']+'\n'+('Установлений.' if present else 'Поки не встановлений. Використай пакет або імпорт файлу.')+' Джерело: https://github.com/'+entry['repo'])
        if present:self.family.setCurrentFont(QFont(entry['family']))
        self.preview_font()

    def preview_font(self,*_):
        family=self.family.currentFont().family()
        escaped=family.replace('\\','\\\\').replace('"','\\"')
        self.sample.setStyleSheet(f'background:#17243a; border-radius:10px; padding:14px; font-family:"{escaped}"; font-size:{self.size.value()+5}pt;')
        self.sample.setText(self.sample_text.text())
        raw=QRawFont.fromFont(QFont(family,self.size.value()))
        missing=''.join(char for char in 'ҐґЄєІіЇї' if not raw.supportsCharacter(ord(char)))
        self.glyphs.setText('Українські Ґ Є І Ї підтримуються цим шрифтом.' if not missing else 'Для цих українських літер може використовуватися запасний шрифт: '+missing)

    def refresh_fonts(self):
        current=self.family.currentFont()
        self.family.setCurrentFont(current)
        self.font_recommendation()

    def install_font(self):
        entry=self.library['fonts'][self.font_recs.currentIndex()]
        if not shutil.which('pacman'):
            self.panel.note('Пакетний спосіб призначений для Arch. На іншій системі імпортуй файл шрифту або встанови його зі свого менеджера пакетів.')
            return
        try:
            executable,args=terminal_command(['--dependencies',json.dumps(['font:'+entry['id']])])
            started=QProcess.startDetached(executable,args)
            if not (started[0] if isinstance(started,tuple) else started):raise ValueError('Не вдалося відкрити термінал.')
            self.panel.note('Шрифт установлюється в терміналі. Після завершення онови список; за потреби перезапусти студію.')
        except ValueError as exc:self.panel.note(str(exc))

    def apply_fonts(self):
        font=QFont(self.family.currentFont().family(),self.size.value())
        mono=QFont(self.mono.currentFont().family(),self.size.value())
        changes={key:(mono.toString() if key[2]=='fixed' else QFont(font.family(),max(8,self.size.value()-1)).toString() if key[2]=='smallestReadableFont' else font.toString()) for key in FONT_KEYS}
        self.backend.apply_settings('fonts',changes,result(self.panel))

    def import_font_file(self):
        path,_=QFileDialog.getOpenFileName(self,'Імпортувати шрифт',str(Path.home()),'Шрифти (*.ttf *.otf *.ttc)')
        if not path:return
        try:
            target=import_font(path)
            font_id=QFontDatabase.addApplicationFont(str(target))
            if font_id<0:raise ValueError('Не вдалося зареєструвати шрифт.')
            families=QFontDatabase.applicationFontFamilies(font_id)
            if families:self.family.setCurrentFont(QFont(families[0]))
            if shutil.which('fc-cache'):
                process=QProcess(self);process.start('fc-cache',['-f',str(target.parent)])
                self.font_cache_process=process
            self.panel.note('Шрифт імпортовано. Можна переглянути й застосувати його.')
        except (OSError,ValueError) as exc:self.panel.note(str(exc))

    def icon_page(self):
        page=QWidget();layout=QVBoxLayout(page)
        layout.addWidget(QLabel('Обери набір. Нижче видно, як виглядатимуть іконки.'))
        self.icon_choice=QComboBox();layout.addWidget(self.icon_choice)
        self.icon_grid=QGridLayout();layout.addLayout(self.icon_grid)
        self.icon_samples=[]
        for index,(name,label) in enumerate([('folder','Папка'),('user-home','Домівка'),('applications-internet','Інтернет'),('utilities-terminal','Термінал'),('systemsettings','Параметри'),('text-x-generic','Документ')]):
            box=QVBoxLayout();image=QLabel();image.setFixedSize(76,76);image.setAlignment(Qt.AlignmentFlag.AlignCenter)
            text=QLabel(label);text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(image);box.addWidget(text)
            self.icon_grid.addLayout(box,index//3,index%3)
            self.icon_samples.append((name,image))
        self.icon_choice.currentIndexChanged.connect(self.preview_icons)
        apply=QPushButton('Встановити ці іконки');apply.setProperty('role','primary')
        apply.clicked.connect(self.apply_icons);layout.addWidget(apply)
        more=QPushButton('Інші набори та налаштування');more.setCheckable(True);layout.addWidget(more)
        self.icon_extras=QWidget();extra=QVBoxLayout(self.icon_extras)
        self.icon_recs=QComboBox()
        self.icon_entries=[e for e in self.panel.catalog_page.items if e['kind']=='Іконки']
        for entry in self.icon_entries:self.icon_recs.addItem(entry['name'],entry['id'])
        extra.addWidget(QLabel('Можна завантажити ще один набір:'))
        extra.addWidget(self.icon_recs)
        gallery=QPushButton('Подивитися приклад')
        gallery.clicked.connect(lambda:choose_catalog(self.panel,self.icon_recs.currentData()))
        extra.addWidget(gallery)
        install=QPushButton('Завантажити й установити…')
        install.clicked.connect(lambda:choose_catalog(self.panel,self.icon_recs.currentData(),True))
        extra.addWidget(install)
        refresh=QPushButton('Оновити список');refresh.clicked.connect(self.refresh_icons);extra.addWidget(refresh)
        local=QPushButton('Додати набір зі своєї папки…');local.clicked.connect(self.import_icon_folder);extra.addWidget(local)
        undo=QPushButton('Повернути попередні іконки');undo.clicked.connect(lambda:self.backend.restore('icons',result(self.panel)));extra.addWidget(undo)
        layout.addWidget(self.icon_extras);self.icon_extras.hide()
        more.toggled.connect(self.icon_extras.setVisible)
        layout.addStretch();self.refresh_icons()
        return page

    def refresh_icons(self):
        self.icon_inventory=installed_icons()
        self.icon_choice.clear()
        for key,value in self.icon_inventory.items():self.icon_choice.addItem(value['name'],key)
        preferred=next((key for key in [QIcon.themeName(),'breeze-dark','breeze','Papirus-Dark'] if key in self.icon_inventory),None)
        if preferred:self.icon_choice.setCurrentIndex(self.icon_choice.findData(preferred))
        self.preview_icons()

    def preview_icons(self,*_):
        theme=self.icon_choice.currentData()
        for name,label in self.icon_samples:
            image=theme_icon(theme,name,self.icon_inventory)
            if image.isNull():label.setText('—')
            else:label.setPixmap(image.pixmap(64,64))

    def apply_icons(self):
        theme=self.icon_choice.currentData()
        if theme not in self.icon_inventory:self.panel.note('Спочатку вибери встановлений набір.');return
        self.backend.apply_settings('icons',{('kdeglobals','Icons','Theme'):theme},result(self.panel))

    def import_icon_folder(self):
        if self.worker.state()!=QProcess.ProcessState.NotRunning:return
        path=QFileDialog.getExistingDirectory(self,'Папка іконок із index.theme',str(Path.home()))
        if path:
            self.panel.note('Імпортую набір іконок…')
            self.worker.start(sys.executable,[str(Path(__file__).with_name('appearance_assets.py')),'--import-icons',path])

    def imported_icons(self,code,status):
        output=bytes(self.worker.readAllStandardOutput()).decode(errors='replace')
        if code or status!=QProcess.ExitStatus.NormalExit:
            error=bytes(self.worker.readAllStandardError()).decode(errors='replace')
            self.panel.note((output or error or self.worker.errorString())[:280]);return
        self.refresh_icons();self.panel.note('Набір імпортовано. Вибери його та застосуй.')


class AnimationDemo(QWidget):
    def __init__(self):
        super().__init__();self.setMinimumHeight(175);self.mode='scale';self.started=time.monotonic()
        self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self.update)
    def showEvent(self,event):super().showEvent(event);self.timer.start()
    def hideEvent(self,event):self.timer.stop();super().hideEvent(event)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor('#0d182b'))
        phase=(time.monotonic()-self.started)%3/3
        pulse=(1-math.cos(phase*math.tau))/2
        opacity=.3+.7*pulse if self.mode=='fade' else 1
        scale=.65+.35*pulse if self.mode in ('scale','glide','magiclamp','squash') else 1
        x=self.width()/2-110*scale
        y=24+math.sin(phase*math.tau)*12 if self.mode=='wobblywindows' else 24
        p.setOpacity(opacity);p.setPen(QPen(QColor('#9ed8ff'),1.4));p.setBrush(QColor('#273e61'))
        p.drawRoundedRect(QRectF(x,y,220*scale,120*scale),14,14)
        p.setBrush(QColor('#bddbff'));p.setPen(Qt.PenStyle.NoPen)
        for i in range(3):p.drawEllipse(QRectF(x+14+i*14,y+12,6,6))
        p.setPen(QColor('#d8e9ff'));p.drawText(QRectF(x+10,y+40,200*scale,40),Qt.AlignmentFlag.AlignCenter,'Desktop Studio')
        p.end()


class AnimationsPage(QWidget):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.backend=panel.c.appearance
        layout=QVBoxLayout(self)
        title=QLabel('Анімації та ефекти вікон KDE');title.setStyleSheet('font-size:24px; font-weight:700;');layout.addWidget(title)
        self.demo=AnimationDemo();layout.addWidget(self.demo)
        info=QLabel('Ілюстрація руху, а не точний рендер ефекту KWin. Доступність справжніх ефектів перевіряється у твоїй сесії.');info.setWordWrap(True);layout.addWidget(info)
        refresh=QPushButton('Перевірити доступні ефекти KWin');refresh.clicked.connect(self.refresh);layout.addWidget(refresh)
        presets=QHBoxLayout()
        for label,profile in [('М’яко','soft'),('Пружно','playful'),('Менше анімації','quiet')]:
            button=QPushButton(label);button.clicked.connect(lambda checked=False,profile=profile:self.preset(profile));presets.addWidget(button)
        layout.addLayout(presets)
        grid=QGridLayout();layout.addLayout(grid);self.checks={}
        for index,(key,(name,description)) in enumerate(EFFECTS.items()):
            check=QCheckBox(name+' · не перевірено');check.setToolTip(description);check.setEnabled(False)
            check.toggled.connect(lambda checked,key=key:self.selected_effect(key,checked))
            self.checks[key]=check;grid.addWidget(check,index//2,index%2)
        apply=QPushButton('Застосувати вибрані анімації');apply.setIcon(icon('motion'));apply.clicked.connect(self.apply);layout.addWidget(apply)
        undo=QPushButton('Повернути попередні анімації');undo.clicked.connect(lambda:self.backend.restore('animations',result(panel)));layout.addWidget(undo)
        layout.addStretch()

    def selected_effect(self,key,enabled):
        if enabled:
            self.demo.mode=key;self.demo.started=time.monotonic()
            groups=[{'scale','fade','glide'},{'magiclamp','squash'}]
            for group in groups:
                if key in group:
                    for other in group-{key}:self.checks[other].setChecked(False)

    def refresh(self):
        def finished(okay,message):
            self.panel.note(message)
            if not okay:return
            for key,check in self.checks.items():
                check.blockSignals(True)
                check.setEnabled(key in self.backend.available)
                check.setText(EFFECTS[key][0]+('' if key in self.backend.available else ' · недоступно'))
                check.setChecked(key in self.backend.loaded)
                check.blockSignals(False)
        self.backend.refresh_effects(finished)

    def preset(self,name):
        if not self.backend.available:self.panel.note('Спочатку перевір доступні ефекти KWin.');return
        profiles={'soft':{'fade','magiclamp','maximize','fadingpopups','blur','contrast'},'playful':{'scale','magiclamp','wobblywindows','slide','maximize','blur','contrast'},'quiet':{'blur','contrast','overview'}}
        for key,check in self.checks.items():
            if check.isEnabled():check.setChecked(key in profiles[name])

    def apply(self):
        values={key:check.isChecked() for key,check in self.checks.items() if check.isEnabled()}
        self.backend.apply_effects(values,result(self.panel))
