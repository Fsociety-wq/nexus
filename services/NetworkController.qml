import QtQuick
import Quickshell.Networking

QtObject {
    id: root
    property var backend:null
    property var devices:[]
    readonly property bool available:!!backend && backend.backend===NetworkBackendType.NetworkManager
    readonly property bool enabled:available && backend.wifiEnabled
    readonly property bool hardwareEnabled:available && backend.wifiHardwareEnabled
    readonly property var wifiDevices:devices.filter(d=>d && d.type===DeviceType.Wifi)
    readonly property var networks:{
        const found=[];
        for(const device of wifiDevices) for(const network of device.networks.values) if(network && network.name) found.push(network);
        return found.sort((a,b)=>Number(b.connected)-Number(a.connected) || b.signalStrength-a.signalStrength || a.name.localeCompare(b.name));
    }
    property bool desiredConnection:true
    property var pending:null
    property var passwordTarget:null
    property string message:''
    readonly property bool busy:pending!==null || radioPending
    property bool radioPending:false
    property bool desiredRadio:false
    signal passwordRequested(var network)
    function hasNetwork(n) {return available && networks.indexOf(n)>=0;}
    function psk(n) {return n && [WifiSecurityType.WpaPsk,WifiSecurityType.Wpa2Psk,WifiSecurityType.Sae].indexOf(n.security)>=0;}
    function connectable(n) {return hasNetwork(n) && (n.known || psk(n) || n.security===WifiSecurityType.Open || n.security===WifiSecurityType.Owe);}
    function setEnabled(value) {
        if (!available || typeof value!=='boolean' || busy || value && !hardwareEnabled) return false;
        if (value===enabled) return true;
        desiredRadio=value;radioPending=true;message='Змінюємо стан Wi-Fi…';deadline.restart();backend.wifiEnabled=value;return true;
    }
    function request(n) {
        if (!hasNetwork(n) || !enabled || !hardwareEnabled || busy || n.stateChanging || n.connected || !connectable(n)) return false;
        if (!n.known && psk(n)) {passwordTarget=n;passwordRequested(n);return true;}
        return connect(n,null);
    }
    function connect(n,password) {
        if (!hasNetwork(n) || !enabled || !hardwareEnabled || busy || n.stateChanging || n.connected) return false;
        if (password!==null) {
            if (!psk(n) || typeof password!=='string' || password.length>1024 || (n.security===WifiSecurityType.Sae ? password.length===0 : !(/^[\x20-\x7e]{8,63}$/.test(password) || /^[a-fA-F0-9]{64}$/.test(password)))) {message='Перевір пароль: WPA/WPA2 потребує 8–63 звичайних символів або 64 шістнадцяткові знаки.';return false;}
        }
        passwordTarget=null;desiredConnection=true;pending=n;message='Підключаємося…';deadline.restart();
        if (password===null)n.connect();else n.connectWithPsk(password);
        return true;
    }
    function disconnect(n) {
        if (!hasNetwork(n) || !n.connected || busy || n.stateChanging) return false;
        desiredConnection=false;pending=n;message='Від’єднуємо мережу…';deadline.restart();n.disconnect();return true;
    }
    function cancelPassword() {passwordTarget=null;}
    function failed(reason) {
        const n=pending;pending=null;deadline.stop();
        if (!hasNetwork(n)) {message='Мережа більше недоступна.';return;}
        if (desiredConnection && reason===ConnectionFailReason.NoSecrets && psk(n)) {message='Потрібен правильний пароль.';passwordTarget=n;passwordRequested(n);}
        else message=reason===ConnectionFailReason.WifiNetworkLost?'Мережа зникла. Спробуй підійти ближче.':'Не вдалося підключитися. Перевір мережу, пароль і права NetworkManager.';
    }
    function reconcile() {
        if (pending && (!hasNetwork(pending) || !enabled)) {pending=null;deadline.stop();message='Підключення перерване: мережа чи адаптер недоступні.';}
        if (passwordTarget && (!hasNetwork(passwordTarget) || !enabled)) passwordTarget=null;
        if (pending && pending.connected===desiredConnection) {pending=null;deadline.stop();message=desiredConnection?'Підключено.':'Мережу від’єднано.';}
        if (radioPending && available && enabled===desiredRadio) {radioPending=false;deadline.stop();message=enabled?'Wi-Fi увімкнено.':'Wi-Fi вимкнено.';}
    }
    onNetworksChanged:reconcile()
    onEnabledChanged:reconcile()
    property Connections pendingEvents:Connections {
        target:root.pending
        function onConnectionFailed(reason){root.failed(reason);}
        function onConnectedChanged(){root.reconcile();}
    }
    function expire(){pending=null;radioPending=false;deadline.stop();message='Час очікування минув. Перевір стан NetworkManager і спробуй ще раз.';}
    property Timer deadline:Timer {interval:30000;onTriggered:root.expire()}
}
