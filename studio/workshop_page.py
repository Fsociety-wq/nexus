"""Optional creative tools, kept out of the three-action home screen."""
import json,random
from pathlib import Path
from PySide6.QtCore import Qt,QStandardPaths
from PySide6.QtGui import QColor,QPixmap
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QSpinBox,QTabWidget,QColorDialog,QFileDialog
from wallpaper_maker import PALETTES,RESOLUTIONS,validate,render,key,save


class WorkshopPage(QWidget):
    def __init__(self,panel):
        super().__init__();self.panel=panel;self.c=panel.c
        layout=QVBoxLayout(self)
        tabs=QTabWidget()
        tabs.addTab(self.maker_page(),'Власні шпалери')
        tabs.addTab(self.cursor_page(),'Курсор')
        layout.addWidget(tabs)

    def maker_page(self):
        page=QWidget();layout=QVBoxLayout(page)
        layout.addWidget(QLabel('Створи шпалери зі своїх кольорів. Прев’ю не змінює робочий стіл.'))
        self.recipe={'pattern':'gradient','colors':list(PALETTES['Лаванда']),'seed':0}
        try:self.recipe=validate(json.loads(str(self.c.settings.value('wallpaper_maker','{}'))))
        except (ValueError,TypeError):pass
        self.pattern=QComboBox()
        for label,name in [('М’який градієнт','gradient'),('Крапкова сітка','dots'),('Орбіти','orbits')]:self.pattern.addItem(label,name)
        self.pattern.setCurrentIndex(self.pattern.findData(self.recipe['pattern']))
        self.palette=QComboBox();self.palette.addItem('Мої кольори');self.palette.addItems(PALETTES.keys())
        for name,colors in PALETTES.items():
            if self.recipe['colors']==colors:self.palette.setCurrentText(name)
        form=QFormLayout();layout.addLayout(form)
        form.addRow('Візерунок',self.pattern);form.addRow('Палітра',self.palette)
        row=QHBoxLayout();self.color_buttons=[]
        for index in range(3):
            button=QPushButton();button.clicked.connect(lambda checked=False,index=index:self.choose_color(index))
            self.color_buttons.append(button);row.addWidget(button)
        layout.addLayout(row)
        self.seed=QSpinBox();self.seed.setRange(0,9999);self.seed.setValue(self.recipe['seed'])
        roll=QPushButton('Ще варіант');roll.clicked.connect(lambda:self.seed.setValue((self.seed.value()+random.SystemRandom().randrange(1,10000))%10000))
        variants=QHBoxLayout();variants.addWidget(QLabel('Варіант'));variants.addWidget(self.seed);variants.addWidget(roll);layout.addLayout(variants)
        self.preview=QLabel();self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter);self.preview.setFixedHeight(150)
        layout.addWidget(self.preview)
        self.resolution=QComboBox()
        for width,height in RESOLUTIONS:self.resolution.addItem(f'{width} × {height}',(width,height))
        layout.addWidget(self.resolution)
        actions=QHBoxLayout()
        export=QPushButton('Зберегти PNG…');export.clicked.connect(self.export_image)
        stage=QPushButton('Вибрати як шпалери');stage.setProperty('role','primary');stage.clicked.connect(self.stage_image)
        actions.addWidget(export);actions.addWidget(stage);layout.addLayout(actions)
        self.pattern.currentIndexChanged.connect(self.update_preview)
        self.seed.valueChanged.connect(self.update_preview)
        self.palette.currentIndexChanged.connect(self.select_palette)
        layout.addStretch();self.update_preview()
        return page

    def select_palette(self,index):
        if index:
            self.recipe['colors']=list(PALETTES[self.palette.currentText()]);self.update_preview()

    def choose_color(self,index):
        color=QColorDialog.getColor(QColor(self.recipe['colors'][index]),self,'Колір шпалер')
        if color.isValid():
            self.recipe['colors'][index]=color.name();self.palette.setCurrentIndex(0);self.update_preview()

    def update_preview(self,*_):
        self.recipe.update(pattern=self.pattern.currentData(),seed=self.seed.value())
        image=render(self.recipe)
        self.preview.setPixmap(QPixmap.fromImage(image).scaled(480,150,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        for index,button in enumerate(self.color_buttons):
            color=QColor(self.recipe['colors'][index]);text='#151515' if color.lightnessF()>.6 else '#f5f5f5'
            button.setText(f'Колір {index+1}')
            button.setStyleSheet(f'background:{color.name()};color:{text};border:1px solid #73738a;padding:9px;')
        self.c.settings.setValue('wallpaper_maker',json.dumps(validate(self.recipe)))

    def export_image(self):
        path,_=QFileDialog.getSaveFileName(self,'Зберегти шпалери',str(Path.home()/'Dot-Studio.png'),'PNG (*.png)')
        if not path:return
        if Path(path).suffix.lower()!='.png':path+='.png'
        try:
            width,height=self.resolution.currentData();save(render(self.recipe,width,height),path)
            self.panel.note('Шпалери збережено: '+Path(path).name)
        except (OSError,ValueError) as exc:self.panel.note(str(exc))

    def stage_image(self):
        try:
            size=self.resolution.currentData()
            root=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'seasonal-overlay/generated-wallpapers'
            root.mkdir(parents=True,exist_ok=True)
            path=root/(key(self.recipe,size)+'.png')
            save(render(self.recipe,*size),path)
            if self.panel.use_wallpaper_file(str(path)):self.panel.open_section(1)
        except (OSError,ValueError) as exc:self.panel.note(str(exc))

    def cursor_page(self):
        page=QWidget();layout=QVBoxLayout(page);form=QFormLayout();layout.addLayout(form)
        mode=QComboBox()
        for label,value in [('Вимкнено','off'),('М’який ореол','halo'),('Слід-комета','comet')]:mode.addItem(label,value)
        mode.setCurrentIndex(mode.findData(self.c.accents.mode))
        def change_mode():
            self.c.accents.configure('mode',mode.currentData())
            self.c.tick()
        mode.currentIndexChanged.connect(change_mode)
        self.cursor_mode=mode;form.addRow('Підсвічування',mode)
        size=QSpinBox();size.setRange(10,48);size.setValue(self.c.accents.size)
        size.valueChanged.connect(lambda value:self.c.accents.configure('size',value));form.addRow('Розмір',size)
        color=QPushButton('Обрати колір…')
        def choose():
            selected=QColorDialog.getColor(QColor(self.c.accents.color),self,'Колір курсора')
            if selected.isValid():self.c.accents.configure('color',selected.name())
        color.clicked.connect(choose);layout.addWidget(color)
        off=QPushButton('Вимкнути підсвічування');off.clicked.connect(lambda:mode.setCurrentIndex(0));layout.addWidget(off)
        note=QLabel('Ефект іде за курсором поверх екрана та пропускає кліки. Загальна пауза в треї приховує ефект. Програма має працювати в треї.')
        note.setWordWrap(True);layout.addWidget(note);layout.addStretch()
        return page
