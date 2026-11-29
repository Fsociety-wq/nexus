"""Optional game/battery rules and per-monitor particles, behind the tools menu."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QFormLayout,QTabWidget,QCheckBox,QLabel,QPushButton,QComboBox


class PlaybackPage(QWidget):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.c=panel.c
        layout=QVBoxLayout(self);tabs=QTabWidget()
        tabs.addTab(self.auto_page(),'Автопауза');tabs.addTab(self.screen_page(),'Екрани')
        layout.addWidget(tabs)

    def auto_page(self):
        page=QWidget();layout=QVBoxLayout(page)
        self.game=QCheckBox('Ігровий режим: пауза під час повноекранного вікна')
        self.game.setChecked(self.c.autoplay.game_enabled)
        self.game.toggled.connect(lambda value:self.c.autoplay.configure(game=value))
        self.battery=QCheckBox('Економія: пауза, коли ноутбук працює від батареї')
        self.battery.setChecked(self.c.autoplay.battery_enabled)
        self.battery.toggled.connect(lambda value:self.c.autoplay.configure(battery=value))
        layout.addWidget(self.game);layout.addWidget(self.battery)
        note=QLabel('Автопауза приховує накладки та призупиняє живі шпалери цієї програми на всіх екранах поточної активності. Ручна пауза зберігається. Ігровий режим реагує також на повноекранне відео чи браузер; звичайне розгорнуте вікно не рахується.')
        note.setWordWrap(True);layout.addWidget(note)
        self.status=QLabel();self.status.setWordWrap(True);self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        refresh=QPushButton('Повторити підключення')
        refresh.clicked.connect(self.reconnect);layout.addWidget(refresh)
        hint=QLabel('Потрібні KDE Plasma 6 / KWin та UPower для визначення батареї. Автопауза не керує сторонніми модулями шпалер. Після оновлення програми перезастосуй її живі шпалери, щоб вони підтримували автопаузу. Студія має працювати в треї.')
        hint.setObjectName('Subtitle');hint.setWordWrap(True);layout.addWidget(hint)
        layout.addStretch();self.c.autoplay.changed.connect(self.update_status);self.update_status()
        return page

    def update_status(self):
        auto=self.c.autoplay
        current='Пауза вручну' if self.c.paused else 'Автопауза: '+auto.reason() if auto.active else 'Ефекти можуть працювати'
        self.status.setText(current+'\nІгровий режим: '+auto.game_status+'\nЖивлення: '+auto.power_status+('\n'+auto.wallpaper_status if auto.wallpaper_status else ''))

    def reconnect(self):
        if self.c.autoplay.game_enabled:self.c.autoplay.start_game()
        self.c.autoplay.poll();self.update_status()

    def screen_page(self):
        page=QWidget();layout=QVBoxLayout(page);form=QFormLayout();layout.addLayout(form)
        self.screen=QComboBox();form.addRow('Екран',self.screen)
        self.enabled=QCheckBox('Показувати частинки на цьому екрані');form.addRow(self.enabled)
        self.mode=QComboBox();self.mode.addItem('Як у загальних налаштуваннях','inherit')
        from main import LABELS
        for value,label in LABELS.items():self.mode.addItem(label,value)
        form.addRow('Ефект',self.mode)
        save=QPushButton('Зберегти для цього екрана');save.setProperty('role','primary');save.clicked.connect(self.save);layout.addWidget(save)
        wall=QPushButton('Обрати шпалери для цього екрана');wall.clicked.connect(self.open_wallpaper);layout.addWidget(wall)
        reset=QPushButton('Повернути загальні налаштування');reset.clicked.connect(self.reset);layout.addWidget(reset)
        note=QLabel('Налаштування пам’ятаються за назвою роз’єму. Колір, кількість і швидкість частинок лишаються спільними. Головний перемикач частинок у розділі «Ефекти» діє на всі екрани. Віджети та GIF залишаються спільними.')
        note.setWordWrap(True);layout.addWidget(note);layout.addStretch()
        self.screen.currentIndexChanged.connect(self.select)
        self.c.app.screenAdded.connect(self.refresh_screens);self.c.app.screenRemoved.connect(self.refresh_screens)
        self.refresh_screens();return page

    def refresh_screens(self,*_):
        selected=self.screen.currentData();self.screen.blockSignals(True);self.screen.clear()
        for screen in self.c.app.screens():self.screen.addItem(screen.name(),screen.name())
        index=self.screen.findData(selected);self.screen.setCurrentIndex(max(0,index));self.screen.blockSignals(False);self.select()

    def select(self,*_):
        name=self.screen.currentData()
        row=self.c.monitors.get(name)
        self.enabled.setChecked(row['enabled']);self.mode.setCurrentIndex(max(0,self.mode.findData(row['mode'])))

    def save(self):
        name=self.screen.currentData()
        if not name:return
        self.c.monitors.set(name,self.mode.currentData(),self.enabled.isChecked())
        for window in self.c.windows:
            if window.screen.name()==name:window.reset();window.update()
        self.panel.note('Профіль екрана '+name+' збережено.')

    def reset(self):
        name=self.screen.currentData();self.c.monitors.reset(name);self.select()
        for window in self.c.windows:
            if window.screen.name()==name:window.reset();window.update()
        self.panel.note('Для цього екрана повернуто загальні налаштування.')

    def open_wallpaper(self):
        name=self.screen.currentData()
        self.panel.open_section(1);self.panel.refresh_wall_targets()
        index=self.panel.wall_target.findData(name)
        if index>=0:self.panel.wall_target.setCurrentIndex(index)
