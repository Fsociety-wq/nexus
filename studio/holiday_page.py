"""A small scene browser and an opt-in calendar, without changing the home."""
import json
from datetime import date
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QPainter,QColor,QLinearGradient
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QComboBox,QListWidget,QPushButton,QSlider,QTabWidget,QLineEdit,QCheckBox,QSpinBox
from holiday_catalog import SCENES,PACKS,QUALITY
from holiday_renderer import HolidayRenderer
from styles import capture,apply,validate


class HolidayPreview(QWidget):
    def __init__(self,controller):
        super().__init__();self.c=controller;self.setMinimumHeight(180);self.setMaximumHeight(220)
        self.scene=next(iter(SCENES));self.renderer=None;self.timer=QTimer(self)
        self.timer.setInterval(50);self.timer.timeout.connect(self.advance)
        self.refresh()

    def refresh(self,scene=None):
        if scene:self.scene=scene
        options=self.c.holidays
        self.renderer=HolidayRenderer(self.scene,options.quality,options.intensity,1,options.greeting)
        self.renderer.reset(1280,720);self.renderer.tick(.2);self.update()

    def advance(self):
        if self.c.effectively_paused:self.timer.setInterval(1000);return
        self.timer.setInterval(50);self.renderer.tick(.05);self.update()

    def showEvent(self,event):super().showEvent(event);self.timer.start()
    def hideEvent(self,event):self.timer.stop();super().hideEvent(event)

    def paintEvent(self,event):
        painter=QPainter(self);gradient=QLinearGradient(0,0,self.width(),self.height())
        gradient.setColorAt(0,QColor('#111c2a'));gradient.setColorAt(1,QColor('#343149'))
        painter.fillRect(self.rect(),gradient)
        self.renderer.draw(painter,self.width(),self.height());painter.end()


class HolidayPage(QWidget):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.c=panel.c;self.model=self.c.holidays
        layout=QVBoxLayout(self);tabs=QTabWidget()
        tabs.addTab(self.scene_page(),'Сцени');tabs.addTab(self.calendar_page(),'Календар');layout.addWidget(tabs)

    def scene_page(self):
        page=QWidget();layout=QVBoxLayout(page)
        self.pack=QComboBox()
        for key,name in PACKS.items():self.pack.addItem(name,key)
        actions=QHBoxLayout();actions.addWidget(self.pack,1)
        use=QPushButton('Увімкнути');use.setProperty('role','primary');use.clicked.connect(self.use_scene)
        actions.addWidget(use);layout.addLayout(actions)
        self.scenes=QListWidget();self.scenes.setFixedHeight(122);layout.addWidget(self.scenes)
        self.preview=HolidayPreview(self.c);layout.addWidget(self.preview)
        note=QLabel('Прев’ю на умовному фоні. На екрані — лише прозорі ефекти, які пропускають кліки.')
        note.setObjectName('Subtitle');note.setWordWrap(True);layout.addWidget(note)
        form=QFormLayout();layout.addLayout(form)
        self.quality=QComboBox()
        for key,row in QUALITY.items():self.quality.addItem(row['name'],key)
        self.quality.setCurrentIndex(self.quality.findData(self.model.quality));form.addRow('Якість',self.quality)
        more=QPushButton('Насиченість, привітання та повернення');more.setCheckable(True);layout.addWidget(more)
        details=QWidget();extra=QFormLayout(details);layout.addWidget(details);details.hide()
        more.toggled.connect(details.setVisible)
        self.intensity=QSlider(Qt.Orientation.Horizontal);self.intensity.setRange(15,100);self.intensity.setValue(round(self.model.intensity*100));extra.addRow('Насиченість',self.intensity)
        self.greeting=QLineEdit(self.model.greeting);self.greeting.setMaxLength(80);self.greeting.setPlaceholderText('Текст для сцени «Твоє привітання»');extra.addRow('Привітання',self.greeting)
        undo=QPushButton('Повернути попередні ефекти');undo.clicked.connect(self.undo);extra.addRow(undo)
        self.pack.currentIndexChanged.connect(self.populate)
        self.scenes.currentRowChanged.connect(self.select)
        self.quality.currentIndexChanged.connect(self.options)
        self.intensity.valueChanged.connect(self.options)
        self.greeting.textChanged.connect(self.options)
        layout.addStretch();self.populate()
        if self.c.current in SCENES:
            self.pack.setCurrentIndex(self.pack.findData(SCENES[self.c.current].pack))
            for row in range(self.scenes.count()):
                if self.scenes.item(row).data(Qt.ItemDataRole.UserRole)==self.c.current:self.scenes.setCurrentRow(row);break
        return page

    def populate(self,*_):
        self.scenes.clear()
        for key,scene in SCENES.items():
            if scene.pack==self.pack.currentData():
                self.scenes.addItem(scene.name);self.scenes.item(self.scenes.count()-1).setData(Qt.ItemDataRole.UserRole,key)
        self.scenes.setCurrentRow(0)

    def selected(self):
        item=self.scenes.currentItem();return item.data(Qt.ItemDataRole.UserRole) if item else None

    def select(self,*_):
        if self.selected():self.preview.refresh(self.selected())

    def options(self,*_):
        self.model.configure(quality=self.quality.currentData(),intensity=self.intensity.value()/100,greeting=self.greeting.text())
        self.preview.refresh(self.selected())
        for window in self.c.windows:
            if self.c.effect_mode(window.screen) in SCENES:window.reset()

    def remember(self):
        if not self.c.settings.contains('holidays/previous'):
            self.c.settings.setValue('holidays/previous',json.dumps(capture(self.c),ensure_ascii=False))
            self.c.settings.setValue('holidays/previous_calendar',self.model.enabled)

    def use_scene(self):
        key=self.selected()
        if not key:return
        self.remember();self.c.set_mode(key)
        self.c.effects_enabled=True;self.c.effect_opacity=1;self.c.tint=''
        self.c.settings.setValue('tint','')
        self.c.settings.setValue('effects_enabled',True);self.c.settings.setValue('effect_opacity',1.)
        self.panel.refresh_appearance_controls();self.update_status()
        message='Сцену «'+SCENES[key].name+'» увімкнено.'
        if any(self.c.monitors.get(w.screen.name())['mode']!='inherit' for w in self.c.windows):message+=' Окремі профілі екранів мають пріоритет.'
        if self.c.effectively_paused:message+=' Зараз діє пауза.'
        self.panel.note(message)

    def undo(self):
        value=self.c.settings.value('holidays/previous','')
        if not value:self.panel.note('Спочатку застосуй сцену або ввімкни календар.');return
        try:
            data=json.loads(str(value));current=capture(self.c)
            data['widget']=current['widget'];data['wallpaper']=current['wallpaper']
            data=validate(data)
            enabled=self.c.settings.value('holidays/previous_calendar',False,type=bool)
            self.model.set_enabled(enabled);apply(self.c,data,remember=False)
            self.calendar.blockSignals(True);self.calendar.setChecked(enabled);self.calendar.blockSignals(False)
            self.panel.refresh_appearance_controls();self.update_status()
            self.c.settings.remove('holidays/previous');self.c.settings.remove('holidays/previous_calendar')
            self.panel.note('Попередні ефекти повернуто.')
        except (ValueError,TypeError,KeyError) as exc:self.panel.note('Не вдалося прочитати копію ефектів: '+str(exc))

    def calendar_page(self):
        page=QWidget();layout=QVBoxLayout(page)
        self.calendar=QCheckBox('Автоматично вмикати сцени за календарем');self.calendar.setChecked(self.model.enabled)
        self.calendar.toggled.connect(self.toggle_calendar);layout.addWidget(self.calendar)
        self.calendar_status=QLabel();self.calendar_status.setWordWrap(True);layout.addWidget(self.calendar_status)
        automatic=QPushButton('Повернутися до календаря');automatic.clicked.connect(self.use_calendar);layout.addWidget(automatic)
        note=QLabel('Готові дати: Новий рік 31.12–02.01, Різдво 24–26.12, 14.02, 31.10, Великдень за східною пасхалією, українські сцени 22.01, 28.06, 23–24.08. В інші дні — звичайний сезон. Власні події мають пріоритет.')
        note.setWordWrap(True);note.setObjectName('Subtitle');layout.addWidget(note)
        form=QFormLayout();layout.addLayout(form)
        self.event_name=QLineEdit();self.event_name.setMaxLength(60);self.event_name.setPlaceholderText('Наприклад: День народження Олени');form.addRow('Назва',self.event_name)
        row=QHBoxLayout();self.day=QSpinBox();self.day.setRange(1,31);self.day.setValue(date.today().day)
        self.month=QSpinBox();self.month.setRange(1,12);self.month.setValue(date.today().month)
        row.addWidget(self.day);row.addWidget(QLabel('число'));row.addWidget(self.month);row.addWidget(QLabel('місяць'));form.addRow('Щороку',row)
        self.event_scene=QComboBox()
        for key,scene in SCENES.items():self.event_scene.addItem(scene.name+' · '+PACKS[scene.pack],key)
        self.event_scene.setCurrentIndex(self.event_scene.findData('holiday_birthday_wish'));form.addRow('Сцена',self.event_scene)
        self.event_message=QLineEdit();self.event_message.setMaxLength(80);self.event_message.setPlaceholderText('Необов’язково: для сцени з привітанням');form.addRow('Текст',self.event_message)
        add=QPushButton('Додати подію');add.clicked.connect(self.add_event);layout.addWidget(add)
        self.events=QListWidget();self.events.setFixedHeight(150);layout.addWidget(self.events)
        remove=QPushButton('Прибрати вибрану подію');remove.clicked.connect(self.remove_event);layout.addWidget(remove)
        hint=QLabel('Події повторюються щороку. 29 лютого — лише у високосні роки. Якщо подій на дату кілька, діє остання додана. Ручний вибір сцени призупиняє календар до повернення в автоматичний режим.')
        hint.setWordWrap(True);hint.setObjectName('Subtitle');layout.addWidget(hint)
        layout.addStretch();self.refresh_events();self.update_status();return page

    def toggle_calendar(self,enabled):
        if enabled:self.remember()
        self.model.set_enabled(enabled)
        if enabled:
            self.c.tint='';self.c.settings.setValue('tint','')
            self.c.set_mode('auto')
        else:self.c.check_calendar()
        self.panel.refresh_appearance_controls();self.update_status()

    def use_calendar(self):
        self.remember()
        self.calendar.setChecked(True)
        if not self.model.enabled:self.model.set_enabled(True)
        self.c.set_mode('auto');self.panel.refresh_appearance_controls();self.update_status()

    def update_status(self):
        if not hasattr(self,'calendar_status'):return
        text='Календар вимкнено.' if not self.model.enabled else 'Календар увімкнено.'
        if self.model.enabled:
            key=self.model.scene_for(date.today())
            text+=' Сьогодні: '+(SCENES[key].name if key else 'звичайний сезон')+'.'
        if self.model.enabled and self.c.mode!='auto':text+=' Зараз діє ручний вибір сцени.'
        if not self.c.effects_enabled:text+=' Частинки вимкнені загальним перемикачем.'
        self.calendar_status.setText(text)

    def refresh_events(self):
        self.events.clear()
        for event in self.model.events:
            self.events.addItem(f"{event['day']:02}.{event['month']:02} · {event['title']} → {SCENES[event['scene']].name}")
            self.events.item(self.events.count()-1).setData(Qt.ItemDataRole.UserRole,event['id'])

    def add_event(self):
        try:
            self.model.add(dict(title=self.event_name.text(),day=self.day.value(),month=self.month.value(),scene=self.event_scene.currentData(),message=self.event_message.text()))
            self.refresh_events();self.c.check_calendar();self.update_status();self.panel.note('Подію додано. Для автоматичного запуску ввімкни календар.')
        except ValueError as exc:self.panel.note(str(exc))

    def remove_event(self):
        item=self.events.currentItem()
        if item:self.model.remove(item.data(Qt.ItemDataRole.UserRole));self.refresh_events();self.c.check_calendar();self.update_status()
