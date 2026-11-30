import QtQuick
import Quickshell.Bluetooth

QtObject {
    id:root
    property var adapters:[]
    property string selectedId:''
    readonly property var adapter:adapters.find(a=>a.adapterId===selectedId) || adapters[0] || null
    readonly property var devices:adapter?adapter.devices.values.filter(d=>d.paired):[]
    property var pendingDevice:null
    property bool desiredConnection:false
    property var pendingAdapter:null
    property bool desiredPower:false
    readonly property bool busy:pendingDevice!==null || pendingAdapter!==null
    property string message:''
    function setPower(value){
        if(!adapter || typeof value!=='boolean' || busy || adapter.state===BluetoothAdapterState.Blocked || adapter.state===BluetoothAdapterState.Enabling || adapter.state===BluetoothAdapterState.Disabling)return false;
        desiredPower=value;pendingAdapter=adapter;message='Змінюємо стан Bluetooth…';deadline.restart();adapter.enabled=value;reconcile();return true;
    }
    function connectDevice(device){
        if(!adapter || !adapter.enabled || busy || devices.indexOf(device)<0 || device.blocked || device.pairing || device.state===BluetoothDeviceState.Connecting || device.state===BluetoothDeviceState.Disconnecting)return false;
        desiredConnection=!device.connected;pendingDevice=device;message=desiredConnection?'Підключаємо пристрій…':'Від’єднуємо пристрій…';deadline.restart();
        if(desiredConnection)device.connect();else device.disconnect();reconcile();return true;
    }
    function reconcile(){
        if(pendingAdapter && adapters.indexOf(pendingAdapter)<0 || pendingDevice && devices.indexOf(pendingDevice)<0){pendingAdapter=null;pendingDevice=null;deadline.stop();message='Пристрій або адаптер більше недоступний.';return;}
        if(pendingAdapter && pendingAdapter.enabled===desiredPower){pendingAdapter=null;deadline.stop();message=desiredPower?'Bluetooth увімкнено.':'Bluetooth вимкнено.';}
        if(pendingDevice && pendingDevice.connected===desiredConnection){pendingDevice=null;deadline.stop();message=desiredConnection?'Пристрій підключено.':'Пристрій від’єднано.';}
    }
    onDevicesChanged:reconcile()
    onAdaptersChanged:reconcile()
    property Connections deviceEvents:Connections {target:root.pendingDevice;function onConnectedChanged(){root.reconcile();}}
    property Connections adapterEvents:Connections {target:root.pendingAdapter;function onEnabledChanged(){root.reconcile();}}
    function expire(){pendingDevice=null;pendingAdapter=null;deadline.stop();message='Bluetooth не підтвердив дію. Перевір живлення пристрою, права та службу BlueZ.';}
    property Timer deadline:Timer {interval:15000;onTriggered:root.expire()}
}
