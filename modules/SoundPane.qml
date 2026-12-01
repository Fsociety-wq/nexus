import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell.Services.Pipewire
import "../services"
import "../components"
import "../themes"

ColumnLayout {
    id:root
    property var controller:state
    property bool mixerOpen:false
    spacing:14
    AudioController {id:state;backend:Pipewire;nodes:Pipewire.nodes.values}
    PwObjectTracker {
        objects:root.controller===state && root.visible?state.outputs.concat(state.inputs,root.mixerOpen?state.streams.slice(0,40):[]):[]
    }
    Caption {text:'Куди виводити звук';font.pixelSize:15;color:Theme.text}
    ComboBox {
        id:output;objectName:'nothing-audio-output';Layout.fillWidth:true
        model:root.controller.outputs
        currentIndex:root.controller.outputs.indexOf(root.controller.sink)
        displayText:root.controller.sink?root.controller.label(root.controller.sink):'Немає активного виходу'
        enabled:root.controller.available && count>0 && !root.controller.busy
        Accessible.name:'Пристрій виведення звуку'
        delegate:ItemDelegate {required property var modelData;required property int index;width:output.width;implicitHeight:40;highlighted:output.highlightedIndex===index;contentItem:Text {text:root.controller.label(modelData);textFormat:Text.PlainText;color:Theme.text;elide:Text.ElideRight;font.pixelSize:14}}
        onActivated:index=>root.controller.prefer(root.controller.outputs[index],'sink')
    }
    AudioLevel {objectName:'nothing-output-controls';controller:root.controller;node:root.controller.sink;accessibleLabel:'Гучність навушників або колонок';Layout.fillWidth:true}
    Caption {text:'Типовий вихід для звуку. Відкрита програма може використовувати власний пристрій.';Layout.fillWidth:true}
    Caption {text:'Мікрофон';font.pixelSize:15;color:Theme.text}
    ComboBox {
        id:input;objectName:'nothing-audio-input';Layout.fillWidth:true
        model:root.controller.inputs
        currentIndex:root.controller.inputs.indexOf(root.controller.source)
        displayText:root.controller.source?root.controller.label(root.controller.source):'Немає активного мікрофона'
        enabled:root.controller.available && count>0 && !root.controller.busy
        Accessible.name:'Пристрій введення звуку'
        delegate:ItemDelegate {required property var modelData;required property int index;width:input.width;implicitHeight:40;highlighted:input.highlightedIndex===index;contentItem:Text {text:root.controller.label(modelData);textFormat:Text.PlainText;color:Theme.text;elide:Text.ElideRight;font.pixelSize:14}}
        onActivated:index=>root.controller.prefer(root.controller.inputs[index],'source')
    }
    AudioLevel {objectName:'nothing-input-controls';controller:root.controller;node:root.controller.source;accessibleLabel:'Рівень мікрофона';Layout.fillWidth:true}
    Caption {text:root.controller.source && root.controller.usable(root.controller.source) && root.controller.source.audio.muted?'Обраний мікрофон програмно вимкнено.':'Кнопка вимикає лише обраний мікрофон у PipeWire. Інші входи залишаються окремими. Аудіо не прослуховується й не записується.';Layout.fillWidth:true}
    Caption {text:!root.controller.available?'Аудіосервер недоступний. Перевір PipeWire і WirePlumber.':!root.controller.outputs.length?'Пристроїв виведення не знайдено.':!root.controller.inputs.length?'Пристроїв введення не знайдено.':'';visible:text!=='';Layout.fillWidth:true}
    Caption {objectName:'nothing-audio-message';text:root.controller.message;visible:text!=='';Layout.fillWidth:true}
    NButton {objectName:'nothing-audio-mixer';text:root.mixerOpen?'Сховати гучність програм':'Гучність програм…';selected:root.mixerOpen;onClicked:root.mixerOpen=!root.mixerOpen}
    ColumnLayout {
        visible:root.mixerOpen;Layout.fillWidth:true;spacing:12
        Repeater {
            model:root.mixerOpen?root.controller.streams.slice(0,40):[]
            delegate:Rectangle {
                required property var modelData
                Layout.fillWidth:true;implicitHeight:100;radius:Theme.smallCorner;color:Theme.surface;border.color:Theme.border
                ColumnLayout {
                    anchors.fill:parent;anchors.margins:12
                    Text {text:root.controller.label(modelData);textFormat:Text.PlainText;color:Theme.text;font.pixelSize:14;elide:Text.ElideRight;Layout.fillWidth:true}
                    AudioLevel {controller:root.controller;node:modelData;accessibleLabel:'Гучність '+root.controller.label(modelData);Layout.fillWidth:true}
                }
            }
        }
        Caption {visible:root.controller.streams.length===0;text:'Зараз немає програм із потоком відтворення. Запусти музику або відео.';Layout.fillWidth:true}
        Caption {visible:root.controller.streams.length>40;text:'Показано перші 40 потоків.';Layout.fillWidth:true}
        Caption {text:'Тут лише потоки відтворення. Один застосунок може мати кілька потоків. Гучність обмежена 100%.';Layout.fillWidth:true}
    }
}
