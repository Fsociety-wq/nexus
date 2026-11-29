"""One-screen application of the original bundled KDE look."""
import json
import shutil
from pathlib import Path
from PySide6.QtCore import QUrl,QStandardPaths
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton,QCheckBox,QComboBox,QGroupBox,QHBoxLayout
from dotline_theme import ASSETS,PACKAGE,install,wallpaper_path
from catalog_preview import ScreenshotLabel
from styles import capture,apply,BUILTINS
from dotline_motion import MOTION_PRESETS,apply_motion
from dotline_preview import MotionPreview
from dotline_accents import ACCENTS,accent_changes


def wallpaper_change(source='',restore=False):
    # Each desktop keeps its own original plugin and our plugin's original values.
    plugin='local.seasonal.studio'
    group=json.dumps(['Wallpaper',plugin,'General'])
    backup=json.dumps(['Wallpaper',plugin,'DotlineBackup'])
    if restore:
        body=f'''d.currentConfigGroup={backup};
            if(d.readConfig("Saved",false)){{
                var old=d.readConfig("Plugin","org.kde.image");
                var previous=JSON.parse(d.readConfig("Values","{{}}"));
                if(old==={json.dumps(plugin)}){{
                    d.currentConfigGroup={group};
                    for(var key in previous)d.writeConfig(key,previous[key]);
                }}
                d.wallpaperPlugin=old;
                d.currentConfigGroup={backup};d.writeConfig("Saved",false);
            }}'''
    else:
        body=f'''var old=d.wallpaperPlugin;
            d.currentConfigGroup={backup};
            if(!d.readConfig("Saved",false)){{
                var previous={{}};
                if(old==={json.dumps(plugin)}){{
                    d.currentConfigGroup={group};
                    previous={{Scene:d.readConfig("Scene","aurora"),Source:d.readConfig("Source",""),Speed:d.readConfig("Speed",1.0),Paused:d.readConfig("Paused",false)}};
                }}
                d.currentConfigGroup={backup};
                d.writeConfig("Plugin",old);d.writeConfig("Values",JSON.stringify(previous));d.writeConfig("Saved",true);
            }}
            d.currentConfigGroup={group};
            if(old!=={json.dumps(plugin)})d.writeConfig("OriginalPlugin",old);
            d.writeConfig("Scene","image");d.writeConfig("Source",{json.dumps(source)});d.writeConfig("Speed",1.0);d.writeConfig("Paused",false);
            d.wallpaperPlugin={json.dumps(plugin)};'''
    return f'var ds=desktopsForActivity(currentActivity());if(!ds.length)throw new Error("Робочих столів немає");for(var i=0;i<ds.length;i++){{var d=ds[i];{body}}}print("SEASONAL_OK");'


class DotlinePage(QWidget):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.c=panel.c;self.backend=self.c.appearance
        layout=QVBoxLayout(self)
        title=QLabel('Dotline')
        title.setStyleSheet('font-size:28px; font-weight:600;')
        layout.addWidget(title)
        note=QLabel('Власна тема для KDE у дусі Nothing OS. Чорний, білий, червоний — і трохи крапок.')
        note.setWordWrap(True);layout.addWidget(note)
        self.preview=ScreenshotLabel();self.preview.setPixmap(QPixmap(str(ASSETS/'preview.png')))
        layout.addWidget(self.preview)
        caption=QLabel('Візуальний приклад. Твої панелі та розташування вікон залишаться на місці. Білі контурні іконки; для відсутніх значків і деталей вікон використовується Breeze.')
        caption.setObjectName('Subtitle');caption.setWordWrap(True);layout.addWidget(caption)
        self.extras=QCheckBox('Також поставити шпалери Dotline та крапковий годинник')
        layout.addWidget(self.extras)
        self.use=QPushButton('Установити тему KDE')
        self.use.setProperty('role','primary');self.use.clicked.connect(self.apply_theme);layout.addWidget(self.use)
        self.undo=QPushButton('Повернути попереднє оформлення')
        self.undo.clicked.connect(self.restore);layout.addWidget(self.undo)
        text=QLabel('Встановлюється лише для твого користувача. Без sudo, завантажень і заміни шрифтів. Це незалежна тема, натхненна Nothing OS.')
        text.setObjectName('Subtitle');text.setWordWrap(True);layout.addWidget(text)
        self.icons_only=QPushButton('Установити лише білі іконки')
        self.icons_only.clicked.connect(self.apply_icons);layout.addWidget(self.icons_only)
        accent=QGroupBox('Трохи кольору');accent_layout=QVBoxLayout(accent)
        self.accent_choice=QComboBox()
        from PySide6.QtGui import QIcon,QColor
        for key,(name,color) in ACCENTS.items():
            swatch=QPixmap(20,20);swatch.fill(QColor(color))
            self.accent_choice.addItem(QIcon(swatch),name,key)
        self.accent_choice.setCurrentIndex(self.accent_choice.findData(str(self.c.settings.value('dotline/accent','signal'))))
        if self.accent_choice.currentIndex()<0:self.accent_choice.setCurrentIndex(0)
        accent_layout.addWidget(self.accent_choice)
        self.accent_preview=QLabel();self.accent_preview.setMinimumHeight(52)
        accent_layout.addWidget(self.accent_preview)
        self.accent_choice.currentIndexChanged.connect(self.preview_accent);self.preview_accent()
        row=QHBoxLayout();self.accent_use=QPushButton('Застосувати акцент');self.accent_undo=QPushButton('Повернути колір')
        self.accent_use.clicked.connect(self.apply_accent);self.accent_undo.clicked.connect(self.restore_accent)
        row.addWidget(self.accent_use);row.addWidget(self.accent_undo);accent_layout.addLayout(row)
        accent_note=QLabel('Колір виділення, посилань і фокусу в KDE. Вибір у списку змінює лише приклад. Найкраще виглядає з темною темою.')
        accent_note.setWordWrap(True);accent_note.setObjectName('Subtitle');accent_layout.addWidget(accent_note)
        layout.addWidget(accent)
        motion=QGroupBox('Власні анімації Dotline');motion_layout=QVBoxLayout(motion)
        self.motion_preview=MotionPreview();motion_layout.addWidget(self.motion_preview)
        self.motion_choice=QComboBox()
        for key,(name,*_) in MOTION_PRESETS.items():self.motion_choice.addItem(name,key)
        self.motion_choice.currentIndexChanged.connect(lambda _:self.motion_preview.choose(self.motion_choice.currentData()))
        motion_layout.addWidget(self.motion_choice)
        self.motion_use=QPushButton('Застосувати анімації');self.motion_use.clicked.connect(self.apply_animations);motion_layout.addWidget(self.motion_use)
        self.motion_undo=QPushButton('Повернути попередні анімації');self.motion_undo.clicked.connect(self.restore_animations);motion_layout.addWidget(self.motion_undo)
        hint=QLabel('Поява вікон і діалогів та м’яке закриття. Мінімум руху залишає лише коротку зміну прозорості. Приклад вище — ілюстрація переходу.')
        hint.setWordWrap(True);hint.setObjectName('Subtitle');motion_layout.addWidget(hint)
        layout.addWidget(motion);layout.addStretch()

    def busy(self,value):
        self.use.setEnabled(not value);self.undo.setEnabled(not value);self.extras.setEnabled(not value)
        for button in (self.icons_only,self.motion_use,self.motion_undo,self.motion_choice,self.accent_choice,self.accent_use,self.accent_undo):button.setEnabled(not value)

    def ready(self):
        if self.backend.commands.busy or self.panel.process is not None:
            self.panel.note('Зачекай, попередня зміна ще виконується.');return False
        return True

    def appearance_done(self,okay,message):
        self.busy(False);self.panel.note(message)

    def preview_accent(self,*_):
        color=ACCENTS[self.accent_choice.currentData()][1]
        self.accent_preview.setText('  Виділений елемент       ·       Посилання       ·       Фокус')
        self.accent_preview.setStyleSheet(f'background:{color}; color:#161616; border-radius:12px; padding:10px;')

    def apply_accent(self):
        if not self.ready():return
        preset=self.accent_choice.currentData()
        self.busy(True)
        def done(okay,message):
            if okay:self.c.settings.setValue('dotline/accent',preset)
            self.appearance_done(okay,message)
        self.backend.apply_settings('dotline_accent',accent_changes(preset),done)

    def restore_accent(self):
        if not self.ready():return
        if not self.backend.backup_file('dotline_accent').exists():
            self.panel.note('Збереженого попереднього акценту ще немає.');return
        self.busy(True)
        def done(okay,message):
            if okay:self.c.settings.remove('dotline/accent')
            self.appearance_done(okay,message)
        self.backend.restore('dotline_accent',done)

    def apply_icons(self):
        if not self.ready():return
        try:install()
        except (OSError,ValueError) as exc:self.panel.note(str(exc));return
        self.busy(True)
        self.backend.apply_settings('icons',{('kdeglobals','Icons','Theme'):'seasonal-dotline'},self.appearance_done)

    def apply_animations(self):
        if not self.ready():return
        try:install()
        except (OSError,ValueError) as exc:self.panel.note(str(exc));return
        self.busy(True)
        apply_motion(self.backend,self.motion_choice.currentData(),self.appearance_done)

    def restore_animations(self):
        if not self.ready():return
        self.busy(True);self.backend.restore('dotline_motion',self.appearance_done)

    def apply_theme(self):
        if self.backend.commands.busy or self.panel.process is not None:
            self.panel.note('Зачекай, попередня зміна ще виконується.');return
        try:
            root=install()
            extras=self.extras.isChecked()
            # Keep the initial overlay until the explicit restore button is used.
            before=json.dumps(capture(self.c),ensure_ascii=False)
        except (OSError,ValueError) as exc:self.panel.note(str(exc));return
        self.busy(True);self.panel.note('Зберігаю попередні кольори й оформлення, потім застосую Dotline…')
        def finished(okay,message):
            self.busy(False)
            if not okay:self.panel.note(message);return
            self.panel.note('Dotline застосовано. Деякі програми оновлюють вигляд після повторного запуску.')
            if not extras:return
            if self.panel.process is not None:
                self.panel.note('Тему застосовано. Дочекайся зміни шпалер і повтори з галочкою.');return
            try:
                destination=root/'plasma/wallpapers/local.seasonal.studio'
                shutil.copytree(Path(__file__).with_name('wallpaper'),destination,dirs_exist_ok=True)
            except OSError as exc:self.panel.note('Тема готова, але не вдалося додати шпалери: '+str(exc));return
            if not self.c.settings.contains('dotline_previous_overlay'):
                self.c.settings.setValue('dotline_previous_overlay',before)
                self.c.settings.setValue('dotline_previous_paused',self.c.settings.value('wallpaper_paused',False,type=bool))
                self.c.settings.setValue('dotline_previous_monitor_pauses',json.dumps(self.c.monitors.pauses))
            # Mark before dispatch so a partially completed script can be restored.
            self.c.settings.setValue('dotline_extra_active',True)
            def done():
                data=BUILTINS['Dotline'].copy()
                data['wallpaper']={'scene':'image','source':str(wallpaper_path(root)),'speed':1.0}
                apply(self.c,data,remember=False)
                self.panel.refresh_appearance_controls()
                self.panel.wall_paused=False
                self.c.monitors.set_paused(None,False)
                self.panel.wall_pause.setText('Призупинити живі шпалери')
            self.panel.run_plasma(wallpaper_change(QUrl.fromLocalFile(str(wallpaper_path(root))).toString()),'Dotline: тему, шпалери та годинник застосовано.',done)
        self.backend.apply_theme(PACKAGE,{PACKAGE:True},finished,feature='dotline')

    def restore(self):
        if self.panel.process is not None:self.panel.note('Дочекайся зміни шпалер.');return
        self.busy(True)
        def finished(okay,message):
            self.busy(False);self.panel.note(message)
            if not okay:return
            if not self.c.settings.value('dotline_extra_active',False,type=bool):return
            def done():
                try:
                    original=json.loads(str(self.c.settings.value('dotline_previous_overlay','')))
                    apply(self.c,original,remember=False)
                    self.panel.refresh_appearance_controls()
                    paused=self.c.settings.value('dotline_previous_paused',False,type=bool)
                    self.c.settings.setValue('wallpaper_paused',paused)
                    saved_pauses=json.loads(str(self.c.settings.value('dotline_previous_monitor_pauses','{}')))
                    self.c.monitors.pauses=saved_pauses if isinstance(saved_pauses,dict) else {}
                    self.c.settings.setValue('monitor_wallpaper_pauses',json.dumps(self.c.monitors.pauses))
                    self.c.settings.remove('dotline_previous_monitor_pauses')
                    self.panel.wall_paused=paused
                    self.panel.wall_pause.setText('Продовжити живі шпалери' if paused else 'Призупинити живі шпалери')
                    self.c.settings.remove('dotline_previous_paused')
                    self.c.settings.remove('dotline_previous_overlay')
                    self.c.settings.remove('dotline_extra_active')
                except (ValueError,TypeError,KeyError) as exc:self.panel.note('Кольори повернуто; перевір копію налаштувань віджетів: '+str(exc))
            self.panel.run_plasma(wallpaper_change(restore=True),'Попередні тема, шпалери та віджети повернуті.',done)
        # If the native restoration finished earlier but the wallpaper call failed,
        # retry just the still-pending wallpaper restoration.
        if not self.backend.backup_file('dotline').exists() and self.c.settings.value('dotline_extra_active',False,type=bool):finished(True,'Повертаю шпалери…')
        else:self.backend.restore('dotline',finished)
