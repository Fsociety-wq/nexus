import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell.Networking
import "../services"
import "../components"
import "../themes"

ColumnLayout {
    id: root
    property var controller:state
    property alias passwordField:password
    readonly property var editor:Apps.entries.find(app=>['nm-connection-editor','org.gnome.nm-connection-editor'].indexOf(Apps.idOf(app))>=0) || null
    spacing:10
    NetworkController {id:state;backend:Networking;devices:Networking.devices.values}
    Instantiator {
        model:root.controller.wifiDevices
        delegate:QtObject {
            required property var modelData
            property Binding scan:Binding {target:modelData;property:'scannerEnabled';value:root.visible && root.controller.enabled;restoreMode:Binding.RestoreBindingOrValue}
        }
    }
    Connections {
        target:root.controller
        function onPasswordRequested(network){password.clear();passwordDialog.open();Qt.callLater(()=>password.forceActiveFocus());}
        function onPasswordTargetChanged(){if(!root.controller.passwordTarget)passwordDialog.close();}
    }
    RowLayout {
        Layout.fillWidth:true
        Switch {objectName:'nothing-wifi-switch';text:'Wi-Fi';checked:root.controller.enabled;enabled:root.controller.available && root.controller.wifiDevices.length>0 && root.controller.hardwareEnabled && !root.controller.busy;onToggled:root.controller.setEnabled(checked);palette.windowText:Theme.text}
        Item {Layout.fillWidth:true}
        Caption {visible:root.controller.busy;text:'Зачекай…'}
    }
    Caption {Layout.fillWidth:true;visible:!root.controller.available || !root.controller.hardwareEnabled || !root.controller.enabled || root.controller.wifiDevices.length===0;text:!root.controller.available?'NetworkManager недоступний. Перевір, чи він встановлений і запущений.':root.controller.wifiDevices.length===0?'Wi-Fi адаптера не знайдено.':!root.controller.hardwareEnabled?'Wi-Fi заблоковано апаратно. Перевір клавішу чи перемикач на ноутбуці.':'Wi-Fi вимкнено.'}
    TextField {id:search;visible:root.controller.enabled && root.controller.networks.length>0;Layout.fillWidth:true;placeholderText:'Знайти мережу…';Accessible.name:'Пошук мережі Wi-Fi';maximumLength:128}
    Repeater {
        model:root.controller.enabled?root.controller.networks.filter(n=>n.name.toLocaleLowerCase().indexOf(search.text.trim().toLocaleLowerCase())>=0).slice(0,60):[]
        delegate:Rectangle {
            required property var modelData
            Layout.fillWidth:true;implicitHeight:72;radius:Theme.smallCorner;color:Theme.surface;border.color:modelData.connected?Theme.accent:Theme.border
            RowLayout {
                anchors.fill:parent;anchors.margins:12;spacing:8
                ColumnLayout {
                    Layout.fillWidth:true;spacing:3
                    Text {text:modelData.name;textFormat:Text.PlainText;elide:Text.ElideRight;color:Theme.text;font.pixelSize:14;Layout.fillWidth:true}
                    Caption {text:(modelData.connected?'Підключено':modelData.stateChanging?'Підключення…':Math.round(modelData.signalStrength*100)+'%')+' · '+(modelData.device?.name || '')+(root.controller.connectable(modelData)?'':' · потрібен профіль');maximumLineCount:1;elide:Text.ElideRight;Layout.fillWidth:true}
                }
                NButton {objectName:'wifi-action-'+modelData.name;text:modelData.connected?'Від’єднати':'Підключити';enabled:!root.controller.busy && !modelData.stateChanging && (modelData.connected || root.controller.connectable(modelData));onClicked:modelData.connected?root.controller.disconnect(modelData):root.controller.request(modelData)}
            }
        }
    }
    Caption {visible:root.controller.networks.length>60;Layout.fillWidth:true;text:'Показано до 60 мереж. Скористайся пошуком, щоб знайти потрібну.'}
    Caption {visible:root.controller.enabled && root.controller.networks.length===0;Layout.fillWidth:true;text:'Шукаємо мережі поблизу… Якщо список порожній, перевір адаптер і NetworkManager.'}
    Caption {visible:root.controller.message!=='';text:root.controller.message;Layout.fillWidth:true}
    NButton {visible:!!root.editor;text:'Розширені профілі мережі';enabled:!Apps.launching;onClicked:Apps.launch(root.editor)}
    Caption {text:'Приховані мережі, VPN та корпоративний Wi-Fi налаштовуються в редакторі профілів. Оболонка не записує паролі у власні файли; NetworkManager може зберегти їх у профілі.';Layout.fillWidth:true}
    Dialog {
        id:passwordDialog;objectName:'nothing-wifi-password-dialog';modal:true;title:'Пароль Wi-Fi';width:Math.min(420,root.width-8)
        onClosed:{password.clear();root.controller.cancelPassword();}
        ColumnLayout {
            width:parent.width;spacing:12
            Caption {text:root.controller.passwordTarget?.name || '';Layout.fillWidth:true}
            TextField {id:password;objectName:'nothing-wifi-password';Layout.fillWidth:true;echoMode:TextInput.Password;maximumLength:1024;inputMethodHints:Qt.ImhSensitiveData|Qt.ImhNoPredictiveText|Qt.ImhNoAutoUppercase;placeholderText:'Пароль мережі';Keys.onReturnPressed:submit.clicked()}
            RowLayout {
                NButton {text:'Скасувати';onClicked:passwordDialog.close()}
                NButton {id:submit;objectName:'nothing-wifi-password-submit';text:'Підключити';selected:true;enabled:!!root.controller.passwordTarget && password.text.length>0;onClicked:{const target=root.controller.passwordTarget;const secret=password.text;password.clear();if(root.controller.connect(target,secret))passwordDialog.close();}}
            }
            Caption {text:root.controller.message;Layout.fillWidth:true}
        }
    }
    Component.onDestruction:password.clear()
}
