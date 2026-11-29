"""Serial, reversible native KDE appearance operations."""
import json
import re
import shutil
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QProcess, QTimer, QStandardPaths

from dotline_accents import ACCENT_KEYS
from dotline_theme import palette_keys
from dotline_motion import MOTION_KEYS,MOTION_EFFECTS

MISSING = '__SEASONAL_MISSING_74ba__'
FONT_KEYS = [('kdeglobals','General',key) for key in ['font','fixed','menuFont','toolBarFont','taskbarFont','smallestReadableFont']] + [('kdeglobals','WM','activeFont')]
ICON_KEYS = [('kdeglobals','Icons','Theme')]
EFFECTS = {
 'scale':('Масштабування','Відкриття та закриття зі зміною розміру.'),
 'fade':('Плавна поява','М’яка зміна прозорості вікон.'),
 'glide':('Ковзання','Відкриття та закриття з просторовим рухом.'),
 'magiclamp':('Чарівна лампа','Згортання вікна до панелі.'),
 'squash':('Стискання','Коротка анімація згортання.'),
 'wobblywindows':('Пружні вікна','Пружний рух під час перетягування.'),
 'slide':('Ковзання стільниць','Перехід між віртуальними стільницями.'),
 'slideback':('Відсунення вікон','Рух вікон, які змінюють порядок.'),
 'maximize':('Плавне розгортання','Перехід до максимального розміру.'),
 'windowaperture':('Розкриття стільниці','Розсування вікон при показі робочого столу.'),
 'fadingpopups':('Плавні меню','Поява й зникнення спливних елементів.'),
 'fallapart':('Розпад','Декоративне закриття вікон.'),
 'sheet':('Аркуш','Розгортання діалогів.'),
 'blur':('Розмиття','Розмиття підтримуваних прозорих областей.'),
 'contrast':('Контраст фону','Покращення читабельності прозорих областей.'),
 'overview':('Огляд вікон','Режим огляду відкритих вікон.'),
 'cube':('Куб стільниць','Просторове перемикання стільниць, якщо доступне.'),
 'zoom':('Масштабування екрана','Збільшення області екрана, якщо доступне.')}
ANIMATION_KEYS = [('kwinrc','Plugins',key+'Enabled') for key in EFFECTS]
THEME_KEYS = FONT_KEYS+ICON_KEYS+[
 ('kdeglobals','KDE','LookAndFeelPackage'),('kdeglobals','General','ColorScheme'),
 ('kdeglobals','KDE','widgetStyle'),('plasmarc','Theme','name'),('kcminputrc','Mouse','cursorTheme'),
 ('ksplashrc','KSplash','Theme')]+[('kwinrc','org.kde.kdecoration2',key) for key in ['library','theme','ButtonsOnLeft','ButtonsOnRight','BorderSize','BorderSizeAuto']]
DOTLINE_KEYS=list(dict.fromkeys(palette_keys()+THEME_KEYS))
GROUPS = {'fonts':FONT_KEYS,'icons':ICON_KEYS,'animations':ANIMATION_KEYS,'theme':THEME_KEYS,'dotline':DOTLINE_KEYS,'dotline_motion':MOTION_KEYS,'dotline_accent':ACCENT_KEYS}


def words(output):
    return set(re.findall(r'[a-zA-Z0-9_.-]+', output))


class Commands(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.error)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.timeout)
        self.steps=[]
        self.current=None
        self.callback=None
        self.busy=False

    def push(self, command, consumer=None, require_true=False):
        self.steps.append((command,consumer,require_true))

    def start(self, callback):
        if self.busy:
            callback(False, 'Зачекай, попередня зміна ще застосовується.')
            return
        self.callback=callback
        self.busy=True
        self.advance()

    def advance(self):
        if not self.steps:
            self.complete(True,'Готово.')
            return
        command,consumer,required=self.steps.pop(0)
        if command is None:
            try:
                consumer('')
            except (OSError,ValueError,KeyError,TypeError) as exc:
                self.complete(False,str(exc))
                return
            self.advance()
            return
        self.current=(consumer,required)
        self.failed_start=False
        self.expired=False
        self.process.start(str(command[0]),list(map(str,command[1:])))
        self.timer.start(12000)

    def timeout(self):
        self.expired=True
        self.process.kill()

    def error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.failed_start=True
            self.finished()

    def finished(self,*_):
        if self.current is None:return
        consumer,required=self.current
        self.current=None
        self.timer.stop()
        text=bytes(self.process.readAllStandardOutput()).decode(errors='replace').strip()
        okay=not self.failed_start and not self.expired and self.process.exitStatus()==QProcess.ExitStatus.NormalExit and self.process.exitCode()==0
        if not okay or (required and text.lower()!='true'):
            self.complete(False, text[:320] or ('KDE не відповідає.' if self.expired else self.process.errorString()))
            return
        try:
            if consumer:consumer(text)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            self.complete(False,str(exc))
            return
        self.advance()

    def complete(self, okay,message):
        self.timer.stop()
        self.steps=[]
        self.current=None
        self.busy=False
        callback,self.callback=self.callback,None
        if callback:callback(okay,message)


class KDEAppearance(QObject):
    def __init__(self,parent=None,state_root=None):
        super().__init__(parent)
        self.commands=Commands(self)
        self.root=Path(state_root) if state_root else Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'seasonal-overlay/appearance-backups'
        self.available=set()
        self.loaded=set()
        self.qdbus=shutil.which('qdbus6') or shutil.which('qdbus')
        self.reader=shutil.which('kreadconfig6')
        self.writer=shutil.which('kwriteconfig6')

    def dbus(self, method,*args):
        return [self.qdbus,'org.kde.KWin','/Effects','org.kde.kwin.Effects.'+method,*args]

    def begin(self, callback):
        if self.commands.busy:
            callback(False,'Зачекай, попередня зміна оформлення ще виконується.')
            return False
        if not all([self.qdbus,self.reader,self.writer]):
            callback(False,'Для цієї дії потрібні інструменти KDE Plasma 6 та qdbus6.')
            return False
        self.commands.steps=[]
        return True

    def refresh_effects(self,callback):
        if not self.begin(callback):return
        c=self.commands
        c.push([self.qdbus,'org.kde.KWin','/Effects','org.freedesktop.DBus.Properties.Get','org.kde.kwin.Effects','listOfEffects'],lambda text:setattr(self,'available',words(text)))
        c.push([self.qdbus,'org.kde.KWin','/Effects','org.freedesktop.DBus.Properties.Get','org.kde.kwin.Effects','loadedEffects'],lambda text:setattr(self,'loaded',words(text)))
        c.start(callback)

    def backup_file(self,feature):
        return self.root/(feature+'.json')

    def read_backup(self,feature):
        data=json.loads(self.backup_file(feature).read_text())
        keys=GROUPS[feature]
        rows=data.get('keys',[]) if isinstance(data,dict) else []
        if (not isinstance(data,dict) or data.get('version')!=1 or not isinstance(rows,list)
            or len(rows)!=len(keys) or any(not isinstance(row,list) or len(row)!=4 or tuple(row[:3])!=key or not isinstance(row[3],str) for row,key in zip(rows,keys))
            or not isinstance(data.get('loaded',[]),list) or any(name not in (MOTION_EFFECTS if feature=='dotline_motion' else EFFECTS) for name in data.get('loaded',[]))):
            raise ValueError('Некоректна копія оформлення; файл залишено для перевірки.')
        return data

    def preflight(self):
        self.commands.push([self.qdbus,'org.kde.KWin','/Effects','org.freedesktop.DBus.Properties.Get','org.kde.kwin.Effects','loadedEffects'],lambda text:setattr(self,'loaded',words(text)))

    def capture(self,feature):
        c=self.commands
        path=self.backup_file(feature)
        if path.exists():
            self.read_backup(feature)
            return
        data={'version':1,'keys':[],'loaded':[]}
        for file,group,key in GROUPS[feature]:
            c.push([self.reader,'--file',file,'--group',group,'--key',key,'--default',MISSING],
                   lambda value,file=file,group=group,key=key:data['keys'].append([file,group,key,value]))
        def save(_):
            if feature in ('animations','dotline_motion'):data['loaded']=sorted(self.loaded & set(MOTION_EFFECTS if feature=='dotline_motion' else EFFECTS))
            self.root.mkdir(parents=True,exist_ok=True)
            temp=path.with_suffix('.tmp')
            temp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
            temp.replace(path)
        c.push(None,save)

    def write(self,key,value,notify=False):
        file,group,name=key
        args=[self.writer,'--file',file,'--group',group,'--key',name]
        if notify:args.append('--notify')
        args += ['--delete'] if value==MISSING else [str(value)]
        self.commands.push(args)

    def notify(self,feature):
        if feature in ('fonts','icons'):
            self.commands.push([sys.executable,str(Path(__file__).with_name('kde_notify.py')),'--'+feature])
        elif feature=='dotline_accent':
            self.commands.push([sys.executable,str(Path(__file__).with_name('kde_notify.py')),'--palette'])
        elif feature in ('animations','theme','dotline','dotline_motion'):
            if feature in ('theme','dotline'):
                self.notify('fonts')
                self.notify('icons')
            self.commands.push([self.qdbus,'org.kde.KWin','/KWin','org.kde.KWin.reconfigure'])

    def apply_settings(self,feature,changes,callback):
        if feature not in ('fonts','icons','dotline_accent') or any(key not in GROUPS[feature] for key in changes):
            callback(False,'Некоректні параметри оформлення.')
            return
        if not self.begin(callback):return
        self.preflight()
        try:self.capture(feature)
        except (OSError,ValueError) as exc:callback(False,str(exc));return
        for key,value in changes.items():self.write(key,value,notify=feature=='dotline_accent')
        self.notify(feature)
        self.commands.start(lambda okay,message:callback(okay,'Оформлення застосовано.' if okay else message+' Копія попередніх параметрів збережена.'))

    def effect_state(self,name,enabled):
        def checked(output):
            if output.lower() not in ('true','false'):raise ValueError('Невідомий стан ефекту '+name)
            if enabled and output.lower()=='false':
                self.commands.push(self.dbus('loadEffect',name),require_true=True)
                self.commands.steps.insert(0,self.commands.steps.pop())
            elif not enabled and output.lower()=='true':
                self.commands.push(self.dbus('unloadEffect',name))
                self.commands.steps.insert(0,self.commands.steps.pop())
        self.commands.push(self.dbus('isEffectLoaded',name),checked)

    def apply_effects(self,desired,callback):
        if not self.begin(callback):return
        if not self.available:
            callback(False,'Спочатку перевір доступні ефекти KWin.')
            return
        if any(name not in self.available or name not in EFFECTS for name in desired):
            callback(False,'Цей ефект недоступний у твоєму KWin.')
            return
        self.preflight()
        try:self.capture('animations')
        except (OSError,ValueError) as exc:callback(False,str(exc));return
        for name,enabled in desired.items():
            self.write(('kwinrc','Plugins',name+'Enabled'),'true' if enabled else 'false')
            self.effect_state(name,enabled)
        self.commands.start(lambda okay,message:callback(okay,'Анімації застосовано.' if okay else message))

    def apply_theme(self,package,installed,callback,feature='theme'):
        if feature not in ('theme','dotline'):
            callback(False,'Некоректний тип теми.');return
        if package not in installed:
            callback(False,'Ця тема ще не встановлена.')
            return
        if not self.begin(callback):return
        tool=shutil.which('plasma-apply-lookandfeel')
        if not tool:callback(False,'Інструмент глобальних тем KDE недоступний.');return
        self.preflight()
        try:self.capture(feature)
        except (OSError,ValueError) as exc:callback(False,str(exc));return
        self.commands.push([tool,'-a',package])
        if feature=='dotline':
            def verify(value):
                if value!=package:raise ValueError('KDE не підтвердив активну тему Dotline. Копія попередніх параметрів збережена.')
            self.commands.push([self.reader,'--file','kdeglobals','--group','KDE','--key','LookAndFeelPackage'],verify)
        self.commands.start(lambda okay,message:callback(okay,'Глобальну тему застосовано.' if okay else message))

    def restore(self,feature,callback):
        if feature not in GROUPS or not self.begin(callback):return
        try:data=self.read_backup(feature)
        except (OSError,ValueError,TypeError) as exc:callback(False,str(exc));return
        if feature=='animations' and not self.available:
            callback(False,'Спочатку перевір доступні ефекти KWin.');return
        self.preflight()
        for row in data['keys']:self.write(tuple(row[:3]),row[3],notify=feature in ('dotline','dotline_accent'))
        if feature in ('animations','dotline_motion'):
            scope=set(MOTION_EFFECTS) if feature=='dotline_motion' else self.available & set(EFFECTS)
            for name in sorted(scope):self.effect_state(name,name in data['loaded'])
        self.notify(feature)
        def finished(okay,message):
            if okay:self.backup_file(feature).unlink(missing_ok=True)
            callback(okay,'Попередні параметри повернуто. Частина програм може потребувати повторного запуску.' if okay else message)
        self.commands.start(finished)
