"""Optional KWin/UPower observers and expiring automatic wallpaper pause leases."""
import json,os,shutil,time
from pathlib import Path
from PySide6.QtCore import QObject,Signal,Slot,ClassInfo,QTimer,QStandardPaths,QProcess
from PySide6.QtDBus import QDBusConnection,QDBusMessage,QDBusPendingCallWatcher,QDBusServiceWatcher
from kde_appearance import Commands
from overlay_backend import is_hyprland

PLUGIN='local.seasonal.studio'
WATCHER='seasonal-studio-gamewatch'
INTERFACE='org.seasonal.Studio.Playback'


def game_script(service):
    return '''var previous=null;
function report(){
 var w=workspace.activeWindow;
 var full=!!(w&&!w.minimized&&!w.desktopWindow&&!w.dock&&w.fullScreen);
 if(full===previous)return;previous=full;
 callDBus(SERVICE,'/Playback','org.seasonal.Studio.Playback','report',full,function(){});
}
function track(w){
 [w.fullScreenChanged,w.minimizedChanged,w.outputChanged,w.closed].forEach(function(s){if(s)s.connect(report);});
}
workspace.windowList().forEach(track);
workspace.windowAdded.connect(function(w){track(w);report();});
workspace.windowRemoved.connect(report);workspace.windowActivated.connect(report);
report();
'''.replace('SERVICE',json.dumps(service))


def lease_script(active,now=None):
    expiry=int((time.time() if now is None else now)*1000)+12000 if active else 0
    group=json.dumps(['Wallpaper',PLUGIN,'General'])
    return f'''var ds=desktopsForActivity(currentActivity());for(var i=0;i<ds.length;i++){{var d=ds[i];if(d.wallpaperPlugin==={json.dumps(PLUGIN)}){{d.currentConfigGroup={group};d.writeConfig("AutoPauseUntil",{expiry});}}}}print("SEASONAL_OK");'''


@ClassInfo(**{'D-Bus Interface':INTERFACE})
class GameReceiver(QObject):
    observed=Signal(bool)
    @Slot(bool)
    def report(self,fullscreen):self.observed.emit(fullscreen)


class AutoPlayback(QObject):
    changed=Signal()
    def __init__(self,settings,parent=None):
        super().__init__(parent);self.settings=settings;self.closed=False
        self.hyprland=is_hyprland()
        self.game_enabled=settings.value('auto_game_pause',False,type=bool)
        self.battery_enabled=settings.value('auto_battery_pause',False,type=bool)
        self.fullscreen=False;self.on_battery=None
        self.game_status='Вимкнено';self.power_status='Вимкнено';self.wallpaper_status=''
        self.qdbus=shutil.which('qdbus6') or shutil.which('qdbus')
        self.commands=Commands(self);self.wallpaper=Commands(self)
        self.receiver=GameReceiver(self);self.receiver.observed.connect(self.game_report)
        self.bus=QDBusConnection.sessionBus();self.service=f'org.seasonal.Studio.p{os.getpid()}'
        self.registered=False;self.loaded=False;self.last_lease=False;self.power_pending=None;self.next_game_retry=0
        self.timer=QTimer(self);self.timer.setInterval(5000);self.timer.timeout.connect(self.poll)
        self.owner=None
        if not self.hyprland:
            self.owner=QDBusServiceWatcher('org.kde.KWin',self.bus,QDBusServiceWatcher.WatchModeFlag.WatchForOwnerChange,self)
            self.owner.serviceOwnerChanged.connect(self.kwin_changed)
        if self.game_enabled or self.battery_enabled:QTimer.singleShot(0,self.start)

    @property
    def active(self):return not self.closed and ((self.game_enabled and self.fullscreen) or (self.battery_enabled and self.on_battery is True))

    def reason(self):
        values=[]
        if self.game_enabled and self.fullscreen:values.append('повноекранне вікно')
        if self.battery_enabled and self.on_battery is True:values.append('живлення від батареї')
        return ', '.join(values)

    def start(self):
        if self.closed:return
        if not (self.game_enabled or self.battery_enabled):return
        if self.game_enabled:self.start_game()
        self.timer.start();self.poll()

    def configure(self,game=None,battery=None):
        if self.closed:return
        if game is not None:
            self.game_enabled=bool(game);self.settings.setValue('auto_game_pause',self.game_enabled)
            if self.game_enabled:self.start_game()
            else:self.fullscreen=False;self.game_status='Вимкнено';self.stop_game()
        if battery is not None:
            self.battery_enabled=bool(battery);self.settings.setValue('auto_battery_pause',self.battery_enabled)
            if not self.battery_enabled:self.on_battery=None;self.power_status='Вимкнено'
        if self.game_enabled or self.battery_enabled:self.timer.start();self.poll()
        else:self.timer.stop();self.sync_wallpaper()
        self.changed.emit()

    def game_report(self,value):
        if self.closed:return
        if not self.game_enabled:return
        self.fullscreen=bool(value)
        self.game_status='Автопауза: повноекранне вікно' if value else 'Працює: повноекранних вікон немає'
        self.sync_wallpaper();self.changed.emit()

    def kwin_changed(self,service,old,new):
        if self.closed:return
        if not self.game_enabled:return
        self.fullscreen=False;self.loaded=False
        self.game_status='KWin перезапускається' if not new else 'Підключаюся до KWin…'
        self.changed.emit();self.sync_wallpaper()
        if new:QTimer.singleShot(800,self.start_game)

    def poll_hyprland(self):
        if self.closed or not self.game_enabled or self.commands.busy:return
        tool=shutil.which('hyprctl')
        if not tool:self.game_status='Потрібен hyprctl для автопаузи';self.changed.emit();return
        def observed(text):
            value=json.loads(text)
            if not isinstance(value,dict):raise ValueError('Hyprland повернув невідомі дані.')
            full=value.get('fullscreen',0)
            self.game_report(isinstance(full,(int,bool)) and full!=0)
        self.commands.push([tool,'-j','activewindow'],observed)
        def done(okay,message):
            if self.closed:return
            if not okay:self.fullscreen=False;self.game_status='Hyprland недоступний: '+message[:140];self.changed.emit()
        self.commands.start(done)

    def start_game(self):
        if self.hyprland:return self.poll_hyprland()
        if self.closed:return
        if self.commands.busy:return
        self.next_game_retry=time.monotonic()+30
        if not self.qdbus or not self.bus.isConnected():
            self.game_status='Немає з’єднання з KDE / D-Bus';self.changed.emit();return
        if not self.registered:
            if not self.bus.registerService(self.service):
                self.game_status='Не вдалося створити D-Bus приймач';self.changed.emit();return
            if not self.bus.registerObject('/Playback',self.receiver,QDBusConnection.RegisterOption.ExportAllSlots):
                self.bus.unregisterService(self.service);self.game_status='Не вдалося підключити приймач';self.changed.emit();return
            self.registered=True
        root=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'seasonal-overlay/runtime'
        try:
            root.mkdir(parents=True,exist_ok=True);script=root/'gamewatch.js';script.write_text(game_script(self.service))
        except OSError as exc:self.game_status=str(exc);self.changed.emit();return
        self.game_status='Підключаюся до KWin…';self.changed.emit()
        self.commands.push([self.qdbus,'org.kde.KWin','/Scripting','org.kde.kwin.Scripting.unloadScript',WATCHER])
        def loaded(text):
            if self.closed:self.loaded=True;self.stop_game();return
            value=int(text.strip())
            if value<0:raise ValueError('KWin не завантажив спостерігач.')
            self.loaded=True
            self.commands.push([self.qdbus,'org.kde.KWin',f'/Scripting/Script{value}','org.kde.kwin.Script.run'])
        self.commands.push([self.qdbus,'org.kde.KWin','/Scripting','org.kde.kwin.Scripting.loadScript',str(script),WATCHER],loaded)
        def done(okay,message):
            if self.closed:return
            if not okay:
                self.fullscreen=False;self.game_status='Ігровий режим недоступний: '+message[:160]
            elif not self.game_enabled:self.stop_game()
            self.changed.emit()
            if okay:QTimer.singleShot(4000,self.check_report)
        self.commands.start(done)

    def check_report(self):
        if self.closed:return
        if self.game_enabled and self.game_status=='Підключаюся до KWin…':
            self.game_status='KWin не підтвердив спостерігач. Натисни «Повторити підключення».'
            self.changed.emit()

    def stop_game(self):
        if self.hyprland:return
        if self.loaded and self.qdbus:
            QProcess.startDetached(self.qdbus,['org.kde.KWin','/Scripting','org.kde.kwin.Scripting.unloadScript',WATCHER])
        self.loaded=False

    def poll(self):
        if self.closed:return
        if self.hyprland and self.game_enabled:self.poll_hyprland()
        if not self.hyprland and self.game_enabled and not self.loaded and not self.commands.busy and time.monotonic()>=self.next_game_retry:self.start_game()
        if self.battery_enabled and self.power_pending is None:
            message=QDBusMessage.createMethodCall('org.freedesktop.UPower','/org/freedesktop/UPower','org.freedesktop.DBus.Properties','Get')
            message.setArguments(['org.freedesktop.UPower','OnBattery'])
            watcher=QDBusPendingCallWatcher(QDBusConnection.systemBus().asyncCall(message,2500),self)
            self.power_pending=watcher
            watcher.finished.connect(self.power_reply)
        self.sync_wallpaper()

    def power_reply(self,watcher):
        if self.closed:self.power_pending=None;watcher.deleteLater();return
        reply=watcher.reply();self.power_pending=None
        value=None
        if reply.type()!=QDBusMessage.MessageType.ErrorMessage and reply.arguments():
            value=reply.arguments()[0]
            if hasattr(value,'variant'):value=value.variant()
        self.on_battery=value if isinstance(value,bool) else None
        self.power_status='Від батареї: автопауза' if value is True else 'Від мережі' if value is False else 'Дані UPower недоступні'
        if not self.battery_enabled:self.on_battery=None;self.power_status='Вимкнено'
        watcher.deleteLater();self.sync_wallpaper();self.changed.emit()

    def sync_wallpaper(self):
        if self.hyprland:return
        if self.closed:return
        if self.wallpaper.busy or not (self.active or self.last_lease):return
        if not self.qdbus:self.wallpaper_status='Для паузи шпалер потрібен qdbus6';return
        active=self.active
        command=[self.qdbus,'org.kde.plasmashell','/PlasmaShell','org.kde.PlasmaShell.evaluateScript',lease_script(active)]
        def verify(output):
            if 'SEASONAL_OK' not in output:raise ValueError('Plasma не підтвердила зміну.')
        self.wallpaper.push(command,verify)
        def done(okay,message):
            if self.closed:return
            if okay:self.last_lease=active;self.wallpaper_status=''
            else:self.wallpaper_status='Не вдалося оновити автопаузу шпалер: '+message[:120]
            self.changed.emit()
            if active!=self.active:self.sync_wallpaper()
        self.wallpaper.start(done)

    def shutdown(self):
        if self.closed:return
        self.closed=True
        self.timer.stop();self.stop_game()
        if self.registered:self.bus.unregisterObject('/Playback');self.bus.unregisterService(self.service);self.registered=False
        # Any outstanding native pause lease expires without depending on this process.
