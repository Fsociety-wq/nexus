import QtQuick
import QtTest
import Quickshell
import Quickshell.Networking
import Quickshell.Bluetooth
import "../modules"
import "../services"

ShellRoot {
    QtObject {id:fakeBackend;property int backend:NetworkBackendType.NetworkManager;property bool wifiEnabled:true;property bool wifiHardwareEnabled:true}
    QtObject {id:wifiDevice;property int type:DeviceType.Wifi;property string name:'wlan-test';property bool scannerEnabled:false;property var networks:({values:[secured,open]})}
    QtObject {
        id:secured
        property string name:'Test secure'
        property var device:wifiDevice
        property int security:WifiSecurityType.Wpa2Psk
        property bool known:false
        property bool connected:false
        property bool stateChanging:false
        property real signalStrength:.9
        property int connections:0
        property string lastSecret:''
        signal connectionFailed(int reason)
        function connect(){++connections;}
        function connectWithPsk(secret){lastSecret=secret;++connections;}
        function disconnect(){connected=false;}
    }
    QtObject {
        id:open
        property string name:'Test open'
        property var device:wifiDevice
        property int security:WifiSecurityType.Open
        property bool known:false
        property bool connected:false
        property bool stateChanging:false
        property real signalStrength:.5
        property int connections:0
        signal connectionFailed(int reason)
        function connect(){++connections;connected=true;}
        function disconnect(){connected=false;}
    }
    NetworkController {id:network;backend:fakeBackend;devices:[wifiDevice]}
    QtObject {id:fakeAdapter;property string adapterId:'test0';property string name:'Test Bluetooth';property bool enabled:true;property int state:BluetoothAdapterState.Enabled;property var devices:({values:[headphones]})}
    QtObject {
        id:headphones
        property string address:'00:00:00:00:00:01'
        property string name:'Test headphones'
        property string deviceName:'Test headphones'
        property bool paired:true
        property bool connected:false
        property bool blocked:false
        property bool pairing:false
        property bool batteryAvailable:true
        property real battery:.75
        property int state:BluetoothDeviceState.Disconnected
        property int calls:0
        function connect(){++calls;connected=true;}
        function disconnect(){++calls;connected=false;}
    }
    BluetoothController {id:bluetooth;adapters:[fakeAdapter]}
    FloatingWindow {
        implicitWidth:700;implicitHeight:740;visible:true
        WifiPane {id:wifi;width:640;controller:network}
        BluetoothPane {id:bt;width:640;controller:bluetooth;visible:false}
        TestCase {id:input;name:'ConnectionsInput';when:false;optional:true}
        Timer {
            interval:50;repeat:true;running:true
            property int stage:0
            property int attempts:0
            property bool handling:false
            function check(value,message){if(!value){console.error('CONNECTIONS_FAIL '+message);Qt.exit(1);throw new Error(message);}}
            onTriggered:{
                if(handling)return;handling=true;
                try{
                    if(++attempts>200){check(false,'timeout');return;}
                    if(stage===0){
                        const button=input.findChild(wifi,'wifi-action-Test secure');
                        if(!button || button.width<=0 || wifi.height<=0)return;
                        check(wifiDevice.scannerEnabled,'visible panel scans');
                        check(network.networks[0]===secured,'signal ordering');
                        check(!network.request({}) && !network.connect({},'testpass'),'stale object rejected');
                        input.mouseClick(button);
                    }else if(stage===1){
                        const dialog=input.findChild(wifi,'nothing-wifi-password-dialog');
                        check(dialog.visible,'new PSK asks password');
                        wifi.passwordField.text='testpass';
                        input.mouseClick(input.findChild(wifi,'nothing-wifi-password-submit'));
                        check(secured.connections===1 && secured.lastSecret==='testpass','password goes directly to API');
                        check(wifi.passwordField.text==='' && !dialog.visible,'password UI cleared');
                        check(network.busy && !network.request(open),'duplicate pending requests blocked');
                        secured.connectionFailed(ConnectionFailReason.NoSecrets);
                    }else if(stage===2){
                        const dialog=input.findChild(wifi,'nothing-wifi-password-dialog');
                        check(dialog.visible,'wrong password can be retried');
                        wifi.passwordField.text='temporary';dialog.close();
                        check(wifi.passwordField.text==='' && network.passwordTarget===null,'cancel clears secret and target');
                        check(!network.connect(secured,'x'),'invalid WPA length');
                        check(network.request(open) && open.connected && !network.busy,'open network connects without password');
                        check(network.disconnect(open) && !open.connected && !network.busy,'disconnect');
                        secured.known=true;check(network.request(secured),'known profile first');
                        network.expire();check(!network.busy && network.message.length>0,'wifi timeout reported');
                        check(network.request(secured),'retry after timeout');
                        secured.connected=true;
                        check(!network.busy,'connected signal clears pending');
                        check(network.setEnabled(false) && !fakeBackend.wifiEnabled,'radio off');
                        fakeBackend.wifiHardwareEnabled=false;check(!network.setEnabled(true),'hardware block respected');
                        fakeBackend.wifiHardwareEnabled=true;network.setEnabled(true);
                        wifi.visible=false;bt.visible=true;
                    }else if(stage===3){
                        check(!wifiDevice.scannerEnabled,'hidden panel stops scanner');
                        input.mouseClick(input.findChild(bt,'bluetooth-action-00:00:00:00:00:01'));
                        check(headphones.connected && headphones.calls===1 && !bluetooth.busy,'paired device connect');
                        check(bluetooth.connectDevice(headphones) && !headphones.connected,'paired device disconnect');
                        headphones.blocked=true;check(!bluetooth.connectDevice(headphones),'blocked device rejected');headphones.blocked=false;
                        check(bluetooth.setPower(false) && !fakeAdapter.enabled,'Bluetooth power');
                        fakeAdapter.state=BluetoothAdapterState.Blocked;check(!bluetooth.setPower(true),'Bluetooth hardware block');
                        bluetooth.adapters=[];check(!bluetooth.connectDevice(headphones),'disconnected adapter rejected');
                        network.devices=[];check(!network.request(secured),'disconnected wifi adapter rejected');
                    }else{
                        check(!network.hasNetwork(secured) && bluetooth.adapter===null,'device removal handled');
                        console.log('CONNECTIONS_PASS');Qt.quit();
                    }
                    ++stage;
                }finally{handling=false;}
            }
        }
    }
}
