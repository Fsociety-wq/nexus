import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell.Bluetooth
import "../services"
import "../components"
import "../themes"

ColumnLayout {
    id:root
    property var controller:state
    readonly property var manager:Apps.entries.find(app=>Apps.idOf(app)==='blueman-manager') || null
    spacing:10
    BluetoothController {id:state;adapters:Bluetooth.adapters.values}
    ComboBox {visible:root.controller.adapters.length>1;Layout.fillWidth:true;model:root.controller.adapters;textRole:'name';currentIndex:root.controller.adapters.indexOf(root.controller.adapter);enabled:!root.controller.busy;onActivated:index=>root.controller.selectedId=root.controller.adapters[index].adapterId;Accessible.name:'Адаптер Bluetooth'}
    Switch {objectName:'nothing-bluetooth-switch';text:'Bluetooth';checked:!!root.controller.adapter && root.controller.adapter.enabled;enabled:!!root.controller.adapter && !root.controller.busy && root.controller.adapter.state!==BluetoothAdapterState.Blocked;onToggled:root.controller.setPower(checked);palette.windowText:Theme.text}
    Caption {Layout.fillWidth:true;text:!root.controller.adapter?'Bluetooth адаптера немає або служба BlueZ недоступна.':root.controller.adapter.state===BluetoothAdapterState.Blocked?'Bluetooth заблоковано апаратно.':!root.controller.adapter.enabled?'Bluetooth вимкнено.':'Збережені пристрої';}
    Repeater {
        model:root.controller.adapter?.enabled?root.controller.devices:[]
        delegate:Rectangle {
            required property var modelData
            Layout.fillWidth:true;implicitHeight:72;radius:Theme.smallCorner;color:Theme.surface;border.color:Theme.border
            RowLayout {
                anchors.fill:parent;anchors.margins:12
                ColumnLayout {
                    Layout.fillWidth:true
                    Text {text:modelData.name || modelData.deviceName || 'Пристрій';textFormat:Text.PlainText;elide:Text.ElideRight;color:Theme.text;font.pixelSize:14;Layout.fillWidth:true}
                    Caption {text:(modelData.connected?'Підключено':modelData.blocked?'Заблоковано':'Не підключено')+(modelData.batteryAvailable?' · '+Math.round(modelData.battery*100)+'%':'')}
                }
                NButton {objectName:'bluetooth-action-'+modelData.address;text:modelData.connected?'Від’єднати':'Підключити';enabled:!root.controller.busy && !modelData.blocked && !modelData.pairing && modelData.state!==BluetoothDeviceState.Connecting && modelData.state!==BluetoothDeviceState.Disconnecting;onClicked:root.controller.connectDevice(modelData)}
            }
        }
    }
    Caption {visible:root.controller.message!=='';text:root.controller.message;Layout.fillWidth:true}
    NButton {visible:!!root.manager;text:'Додати новий пристрій…';enabled:!Apps.launching;onClicked:Apps.launch(root.manager)}
    Caption {Layout.fillWidth:true;text:root.manager?'Нові пристрої й підтвердження PIN відкриваються в системному менеджері Bluetooth.':'Нове спарювання з PIN поки не вбудоване. Для нього потрібен окремий Bluetooth-менеджер, наприклад blueman.'}
}
