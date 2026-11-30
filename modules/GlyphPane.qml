import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../services"
import "../themes"

ScrollView {
    id: root
    clip: true; contentWidth: availableWidth
    palette.highlight: Theme.accent
    palette.button: Theme.hover
    palette.windowText: Theme.text
    palette.base: Theme.background
    palette.text: Theme.text
    ColumnLayout {
        width: root.availableWidth; spacing: 12
        AudioGlyph { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 190; Layout.preferredHeight: 190 }
        CheckBox { objectName: 'nothing-glyph-enable'; text: 'Світло під системний звук'; checked: Settings.values.glyphEnabled; onToggled: Settings.setValue('glyphEnabled',checked); palette.windowText: Theme.text }
        RowLayout {
            Repeater {
                model: [{id:'arcs',name:'Дуги'},{id:'bars',name:'Смуги'},{id:'matrix',name:'Матриця'}]
                NButton { required property var modelData; text: modelData.name; selected: Settings.values.glyphStyle===modelData.id; onClicked: Settings.setValue('glyphStyle',modelData.id) }
            }
        }
        RowLayout {
            NButton { text: 'Монохром'; selected: Settings.values.glyphColor==='white'; onClicked: Settings.setValue('glyphColor','white') }
            NButton { text: 'Колір акценту'; selected: Settings.values.glyphColor==='accent'; onClicked: Settings.setValue('glyphColor','accent') }
        }
        Caption { text: 'Розмір · '+Settings.values.glyphSize+' px' }
        Slider { Layout.fillWidth: true; from:140;to:420;stepSize:10;value:Settings.values.glyphSize; Accessible.name:'Розмір світла'; onPressedChanged: if (!pressed) Settings.setValue('glyphSize',Math.round(value)); Keys.onReleased: Settings.setValue('glyphSize',Math.round(value)) }
        Caption { text: 'Яскравість · '+Settings.values.glyphOpacity+'%' }
        Slider { Layout.fillWidth: true; from:10;to:80;stepSize:5;value:Settings.values.glyphOpacity; Accessible.name:'Яскравість світла'; onPressedChanged: if (!pressed) Settings.setValue('glyphOpacity',Math.round(value)); Keys.onReleased: Settings.setValue('glyphOpacity',Math.round(value)) }
        Caption { Layout.fillWidth: true; text: Settings.values.glyphEnabled && !Theme.motion ? 'Світло призупинене: увімкни рух інтерфейсу та вимкни ощадний режим.' : 'Власний візуалізатор звуку: 8 частотних смуг, до 20 оновлень/с. Потрібен CAVA з PipeWire. Без мікрофона, запису аудіо або мережі.' }
        Caption { visible: GlyphAudio.error!==''; text: GlyphAudio.error; color: Theme.accent; Layout.fillWidth: true }
        NButton { text:'Повторити'; visible: GlyphAudio.halted; enabled: GlyphAudio.wanted; onClicked: GlyphAudio.retry() }
        NButton { text: 'Відкрити Nothing Studio'; enabled: !Apps.launching; onClicked: Apps.launch(Apps.entries.find(app=>Apps.idOf(app)==='nothing-studio')) }
        Caption { text: Apps.error; visible: Apps.error!==''; color: Theme.accent; Layout.fillWidth: true }
    }
}
