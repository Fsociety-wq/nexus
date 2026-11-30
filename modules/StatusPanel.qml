import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Item {
    id:root
    signal closeRequested
    property string tab:'sound'
    ColumnLayout {
        anchors.fill:parent;spacing:14
        RowLayout {
            Heading {text:'Звук і підключення';Layout.fillWidth:true}
            NButton {glyph:'close';Accessible.name:'Закрити підключення';onClicked:root.closeRequested()}
        }
        RowLayout {
            NButton {text:'Звук';selected:root.tab==='sound';onClicked:root.tab='sound'}
            NButton {objectName:'nothing-wifi-tab';text:'Wi-Fi';selected:root.tab==='wifi';onClicked:root.tab='wifi'}
            NButton {objectName:'nothing-bluetooth-tab';text:'Bluetooth';selected:root.tab==='bluetooth';onClicked:root.tab='bluetooth'}
        }
        ScrollView {
            id:scroll;Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:availableWidth;clip:true
            palette.highlight:Theme.accent;palette.button:Theme.hover;palette.text:Theme.text;palette.buttonText:Theme.text;palette.base:Theme.background
            ColumnLayout {
                width:scroll.availableWidth;spacing:14
                ColumnLayout {
                    visible:root.tab==='sound';Layout.fillWidth:true;spacing:14
                    Caption {text:'Гучність звуку';font.pixelSize:14}
                    RowLayout {
                        Layout.fillWidth:true
                        NButton {text:SystemStatus.muted?'Увімкнути звук':'Без звуку';enabled:SystemStatus.audioReady;onClicked:SystemStatus.toggleMute()}
                        Slider {Layout.fillWidth:true;from:0;to:1;stepSize:.05;value:SystemStatus.volume;enabled:SystemStatus.audioReady;onMoved:SystemStatus.setVolume(value);Accessible.name:'Гучність звуку'}
                        Caption {text:SystemStatus.audioReady?Math.round(SystemStatus.volume*100)+'%':'Недоступно'}
                    }
                    Caption {text:SystemStatus.network+(SystemStatus.connection?' · '+SystemStatus.connection:'');Layout.fillWidth:true}
                    Caption {text:SystemStatus.hasBattery?'Заряд · '+SystemStatus.batteryPercent+'%':'Акумулятор недоступний';Layout.fillWidth:true}
                }
                Loader {active:root.tab==='wifi';source:'WifiPane.qml';Layout.fillWidth:true}
                Loader {active:root.tab==='bluetooth';source:'BluetoothPane.qml';Layout.fillWidth:true}
                Caption {text:Apps.error;visible:Apps.error!=='';color:Theme.accent;Layout.fillWidth:true}
            }
        }
    }
}
