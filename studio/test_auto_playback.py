"""Game/battery state, native lease logic and monitor mapping without real mutations."""
import os
os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['QT_QUICK_BACKEND']='software'
import json,subprocess,shutil,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PySide6.QtCore import QSettings,QUrl,QEventLoop,QTimer
from PySide6.QtDBus import QDBusMessage,QDBusVariant
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlEngine,QQmlComponent,QQmlPropertyMap
from auto_playback import AutoPlayback,game_script,lease_script,INTERFACE
from monitor_profiles import MonitorProfiles
from customize import wallpaper_script


class AutomaticPlaybackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([]);cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        from main import Controller
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.settings=QSettings(str(self.root/'settings.ini'),QSettings.Format.IniFormat)
        with patch('main.QSettings',return_value=self.settings),patch('auto_playback.is_hyprland',return_value=False):self.c=Controller(self.app)
        self.auto=self.c.autoplay
        self.sync=patch.object(self.auto,'sync_wallpaper');self.sync.start()

    def tearDown(self):
        self.auto.shutdown();self.sync.stop()
        self.c.timer.stop();self.c.calendar_timer.stop();self.c.tray.hide()
        for window in self.c.windows:window.close()
        if self.c.customization:self.c.customization.hide();self.c.customization.deleteLater()
        self.app.processEvents();self.temp.cleanup()

    def node(self,program,payload):
        result=subprocess.run(['node','-e',program,json.dumps(payload)],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_manual_pause_survives_game_and_battery_transitions(self):
        self.auto.game_enabled=True
        self.auto.game_report(True);self.assertTrue(self.c.effectively_paused)
        self.assertTrue(all(not w.isVisible() for w in self.c.windows))
        self.assertFalse(self.c.paused)
        self.c.pause(True);self.auto.game_report(False)
        self.assertTrue(self.c.effectively_paused);self.assertTrue(self.c.paused)
        self.c.pause(False);self.assertFalse(self.c.effectively_paused)
        self.auto.battery_enabled=True;self.auto.on_battery=True;self.auto.changed.emit()
        self.c.pause(True);self.auto.on_battery=False;self.auto.changed.emit()
        self.assertTrue(self.c.effectively_paused)
        self.c.pause(False);self.assertFalse(self.c.effectively_paused)

    def test_upower_reply_boolean_unknown_and_disabled(self):
        self.auto.battery_enabled=True
        class Reply:
            def __init__(self,value):self.value=value
            def type(self):return QDBusMessage.MessageType.ReplyMessage
            def arguments(self):return [QDBusVariant(self.value)]
        for value,active in [(True,True),(False,False),('unavailable',False)]:
            watcher=SimpleNamespace(reply=lambda value=value:Reply(value),deleteLater=lambda:None)
            self.auto.power_reply(watcher);self.assertEqual(self.auto.active,active)
        self.auto.battery_enabled=False
        self.auto.power_reply(SimpleNamespace(reply=lambda:Reply(True),deleteLater=lambda:None))
        self.assertIsNone(self.auto.on_battery);self.assertFalse(self.auto.active)

    def test_game_script_tracks_fullscreen_not_maximized_and_sends_only_boolean(self):
        script=game_script('org.seasonal.Test')
        self.node('''const assert=require('assert');const script=JSON.parse(process.argv[1]);
function signal(){return {slots:[],connect(fn){this.slots.push(fn)},emit(){this.slots.forEach(fn=>fn())}}}
function window(){let w={fullScreen:false,minimized:false,desktopWindow:false,dock:false};['fullScreenChanged','minimizedChanged','outputChanged','closed'].forEach(k=>w[k]=signal());Object.defineProperty(w,'caption',{get(){throw Error('Titles must not be read')}});return w}
let w=window();let calls=[];let workspace={activeWindow:w,windowList:()=>[w],windowAdded:signal(),windowRemoved:signal(),windowActivated:signal()};
function callDBus(...args){assert.equal(typeof args[4],'boolean');calls.push(args[4])}
eval(script);assert.deepEqual(calls,[false]);w.maximized=true;workspace.windowActivated.emit();assert.deepEqual(calls,[false]);
w.fullScreen=true;w.fullScreenChanged.emit();assert.equal(calls.at(-1),true);
w.minimized=true;w.minimizedChanged.emit();assert.equal(calls.at(-1),false);
w.minimized=false;w.minimizedChanged.emit();assert.equal(calls.at(-1),true);
workspace.activeWindow=null;workspace.windowActivated.emit();assert.equal(calls.at(-1),false);
''',script)

    def test_pause_lease_does_not_modify_manual_pause_or_other_plugins(self):
        self.node('''const assert=require('assert');const scripts=JSON.parse(process.argv[1]);
function d(plugin){return {wallpaperPlugin:plugin,currentConfigGroup:[],data:{Paused:true},writeConfig(k,v){this.data[k]=v}}}
let a=d('local.seasonal.studio'),b=d('org.kde.image');function desktopsForActivity(){return [a,b]}function currentActivity(){return 'active'}function print(){}
eval(scripts.on);assert.equal(a.data.AutoPauseUntil,1012000);assert.equal(a.data.Paused,true);assert.equal(b.data.AutoPauseUntil,undefined);
eval(scripts.off);assert.equal(a.data.AutoPauseUntil,0);assert.equal(a.data.Paused,true);
''',{'on':lease_script(True,now=1000),'off':lease_script(False)})

    def test_qml_lease_expiry_preserves_manual_pause(self):
        ui=Path('wallpaper/contents/ui').absolute()
        source=(ui/'main.qml').read_text().replace('import org.kde.plasma.plasmoid','').replace('WallpaperItem {','Item { property var configuration: testConfiguration',1)
        engine=QQmlEngine();config=QQmlPropertyMap()
        for k,v in dict(Scene='aurora',Source='',Speed=1.,Paused=False,AutoPauseUntil=100000.).items():config.insert(k,v)
        engine.rootContext().setContextProperty('testConfiguration',config)
        component=QQmlComponent(engine);component.setData(source.encode(),QUrl.fromLocalFile(str(ui/'PauseHost.qml')))
        obj=component.create();self.assertIsNotNone(obj,[e.toString() for e in component.errors()])
        obj.setProperty('leaseClock',90000.);self.assertTrue(obj.property('playbackPaused'))
        obj.setProperty('leaseClock',100001.);self.assertFalse(obj.property('playbackPaused'))
        config.insert('Paused',True);self.assertTrue(obj.property('playbackPaused'))
        config.insert('AutoPauseUntil',0.);self.assertTrue(obj.property('playbackPaused'))
        obj.deleteLater();self.app.processEvents()

    def test_monitor_profiles_independent_modes_and_pause_overrides(self):
        self.c.set_mode('winter');self.c.monitors.set('DP-1','rain',True);self.c.monitors.set('DP-2','butterflies',False)
        left=SimpleNamespace(name=lambda:'DP-1');right=SimpleNamespace(name=lambda:'DP-2')
        self.assertEqual(self.c.effect_mode(left),'rain');self.assertEqual(self.c.effect_mode(right),'butterflies')
        self.assertTrue(self.c.effect_enabled(left));self.assertFalse(self.c.effect_enabled(right))
        restored=MonitorProfiles(self.settings);self.assertEqual(restored.get('DP-2')['mode'],'butterflies')
        restored.set_paused(None,True);restored.set_paused('DP-1',False)
        self.assertFalse(restored.paused('DP-1'));self.assertTrue(restored.paused('DP-2'))
        restored.set_paused(None,False);self.assertFalse(restored.paused('DP-2'))
        self.c.monitors.reset('DP-1');self.assertEqual(self.c.effect_mode(left),'winter')

    def test_targeted_wallpaper_ignores_other_monitor_and_rejects_mirrored_ambiguity(self):
        target={'name':'DP-2','geometry':[1920,0,1920,1080]}
        self.node('''const assert=require('assert');const script=JSON.parse(process.argv[1]);
function d(screen){return {screen,wallpaperPlugin:'org.kde.image',currentConfigGroup:[],data:{},readConfig(k,v){return this.data[k]??v},writeConfig(k,v){this.data[k]=v}}}
let a=d(0),b=d(1);function desktopsForActivity(){return [a,b]}function currentActivity(){return 'active'}function print(){}
let mirrored=false;function screenGeometry(n){return {x:mirrored?1920:n*1920,y:0,width:1920,height:1080}}
eval(script);assert.equal(a.wallpaperPlugin,'org.kde.image');assert.equal(b.wallpaperPlugin,'local.seasonal.studio');assert.equal(a.data.Scene,undefined);
a.wallpaperPlugin=b.wallpaperPlugin='org.kde.image';mirrored=true;assert.throws(()=>eval(script));assert.equal(a.wallpaperPlugin,'org.kde.image');assert.equal(b.wallpaperPlugin,'org.kde.image');
''',wallpaper_script('stars',target=target))

    def test_kwin_loader_uses_plasma6_path_and_owned_script_name(self):
        log=self.root/'commands.jsonl';executable=self.root/'qdbus'
        executable.write_text("#!/usr/bin/python3\nimport sys,json\nwith open("+repr(str(log))+",'a') as f:f.write(json.dumps(sys.argv[1:])+'\\n')\nif sys.argv[3].endswith('loadScript'):print('7')\n")
        executable.chmod(0o755)
        class FakeBus:
            def isConnected(self):return True
            def registerService(self,*args):return True
            def registerObject(self,*args):return True
            def unregisterObject(self,*args):pass
            def unregisterService(self,*args):pass
        self.auto.qdbus=str(executable);self.auto.bus=FakeBus();self.auto.game_enabled=True
        with patch('auto_playback.QStandardPaths.writableLocation',return_value=str(self.root/'data')):
            self.auto.start_game()
        loop=QEventLoop();guard=QTimer();guard.setSingleShot(True);guard.timeout.connect(loop.quit);guard.start(5000)
        timer=QTimer();timer.timeout.connect(lambda:loop.quit() if not self.auto.commands.busy else None);timer.start(10)
        loop.exec();timer.stop();guard.stop()
        self.assertFalse(self.auto.commands.busy)
        calls=[json.loads(line) for line in log.read_text().splitlines()]
        self.assertEqual(calls[-1][1],'/Scripting/Script7')
        self.assertEqual(calls[-1][2],'org.kde.kwin.Script.run')
        self.assertTrue(self.auto.loaded)
        with patch('auto_playback.QProcess.startDetached') as stop:
            self.auto.shutdown();stop.assert_called_once()
        self.assertFalse(self.auto.active)

    def test_monitor_page_and_missing_target_do_not_apply_to_wrong_screen(self):
        self.c.open_customization();panel=self.c.customization
        panel.open_section(14);page=panel.playback_page
        self.assertFalse(page.game.isChecked());self.assertFalse(page.battery.isChecked())
        screen_name=self.c.app.screens()[0].name()
        page.screen.clear();page.screen.addItem('DP-TEST','DP-TEST')
        page.mode.setCurrentIndex(page.mode.findData('butterflies'));page.enabled.setChecked(False);page.save()
        self.assertEqual(self.c.monitors.get('DP-TEST'),{'mode':'butterflies','enabled':False})
        panel.wall_target.addItem('Disconnected','not-connected');panel.wall_target.setCurrentIndex(panel.wall_target.count()-1)
        with patch.object(panel,'run_plasma') as apply:
            panel.apply_wallpaper();apply.assert_not_called()
        self.assertIn('від’єднано',panel.status.text())
        panel.refresh_wall_targets();self.assertEqual(panel.wall_target.currentData(),'not-connected')
        panel.wall_target.setCurrentIndex(0);self.assertIsNone(panel.wall_target.currentData())

    def test_local_dbus_receiver_exports_boolean_slot_on_isolated_bus(self):
        if not shutil.which('dbus-run-session'):self.skipTest('dbus-run-session unavailable')
        program='''from PySide6.QtCore import QCoreApplication,QTimer
from PySide6.QtDBus import QDBusConnection,QDBusMessage
from auto_playback import GameReceiver,INTERFACE
app=QCoreApplication([]);bus=QDBusConnection.sessionBus();receiver=GameReceiver();seen=[];receiver.observed.connect(seen.append)
assert bus.registerService('org.seasonal.Test')
assert bus.registerObject('/Playback',receiver,QDBusConnection.RegisterOption.ExportAllSlots)
msg=QDBusMessage.createMethodCall('org.seasonal.Test','/Playback',INTERFACE,'report');msg.setArguments([True]);pending=bus.asyncCall(msg)
QTimer.singleShot(200,app.quit);app.exec();assert seen==[True],seen
'''
        result=subprocess.run(['dbus-run-session','--',sys.executable,'-c',program],capture_output=True,text=True,timeout=10)
        if result.returncode and 'Operation not permitted' in result.stderr and 'bind socket' in result.stderr:
            self.skipTest('Sandbox блокує створення D-Bus сокета; перевірка метаданих виконується окремо.')
        self.assertEqual(result.returncode,0,result.stderr)

    def test_dbus_receiver_metadata_exports_expected_interface_and_slot(self):
        from auto_playback import GameReceiver
        receiver=GameReceiver();meta=receiver.metaObject()
        self.assertGreaterEqual(meta.indexOfSlot('report(bool)'),0)
        values={meta.classInfo(i).name():meta.classInfo(i).value() for i in range(meta.classInfoCount())}
        self.assertEqual(values['D-Bus Interface'],INTERFACE)

if __name__=='__main__':unittest.main()
