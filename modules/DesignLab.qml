import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Item {
    id: root
    signal closeRequested
    property alias promptField: prompt
    property var proposal: null
    property var catalog: []
    property bool browsing: false
    readonly property var galleryItem: galleryLoader.item
    function browsePresets() { browsing = true; }
    property string message: ''
    readonly property var preview: Object.assign({}, Settings.values, proposal?.changes || {})
    readonly property var labels: ({theme:'Тема',accent:'Акцент',panelPosition:'Панель',panelHeight:'Висота панелі',animations:'Анімації',reducedMotion:'Менше руху',showPinnedApps:'Закріплені програми',showDesktopClock:'Годинник на столі',showPanelDate:'Дата на панелі',clockFormat:'Формат часу',desktopMotif:'Тло',clockStyle:'Стиль годинника',iconStyle:'Іконки',roundness:'Заокруглення'})
    function describe(value) {
        if (typeof value === 'boolean') return value ? 'увімкнено' : 'вимкнено';
        const names = {dark:'темна',light:'світла',top:'зверху',bottom:'знизу',balanced:'плавні',enhanced:'виразні',off:'вимкнено',orbit:'орбіта',grid:'крапкова сітка',quiet:'чисте тло',dots:'крапковий',plain:'звичайний',symbolic:'монохромні',original:'від програм'};
        return names[value] || String(value);
    }
    Component.onCompleted: {
        Qt.callLater(() => prompt.forceActiveFocus());
        Settings.execute(['design','presets'], (okay,data,error) => { if (okay) catalog = data.presets; else message = error; });
    }
    function inspect() {
        browsing = false;
        proposal = null;
        Settings.execute(['design', 'plan', prompt.text], (okay, data, error) => {
            if (okay) { proposal = data.proposal; message = 'Перевір зміни нижче. Невідомі слова можуть бути пропущені.'; }
            else message = error;
        });
    }
    Loader {
        id: galleryLoader
        anchors.fill: parent
        active: root.browsing
        sourceComponent: Component {
            PresetGallery {
                entries: root.catalog
                onPresetPicked: presetId => { prompt.text = 'preset:' + presetId; root.inspect(); }
                onCloseRequested: { root.browsing = false; prompt.forceActiveFocus(); }
            }
        }
    }
    ColumnLayout {
        visible: !root.browsing
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading { text: 'Style lab'; Layout.fillWidth: true }
            NButton { glyph: 'close'; Accessible.name: 'Close Style lab'; onClicked: root.closeRequested() }
        }
        Caption {
            Layout.fillWidth: true
            text: 'Опиши вигляд → переглянь → застосуй. Легкий офлайн-помічник розуміє підтримувані фрази.'
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            NButton {
                objectName: 'nothing-browse-presets'
                text: 'Готові стилі · ' + root.catalog.length
                selected: true
                enabled: root.catalog.length > 0 && !Settings.pending
                onClicked: root.browsePresets()
            }
            Caption { text: 'Вибери основу й доповни її своїми словами.'; Layout.fillWidth: true; wrapMode: Text.WordWrap }
        }
        TextArea {
            id: prompt
            objectName: 'nothing-design-prompt'
            Layout.fillWidth: true
            Layout.preferredHeight: 86
            placeholderText: 'Темна, м’які кути, блакитний, панель знизу, плавні анімації…'
            color: Theme.text
            placeholderTextColor: Theme.muted
            font.family: Theme.sans
            font.pixelSize: 13
            wrapMode: TextEdit.Wrap
            selectByMouse: true
            textFormat: TextEdit.PlainText
            enabled: !Settings.pending
            onTextChanged: root.proposal = null
            background: Rectangle { color: Theme.background; radius: Theme.smallCorner; border.color: prompt.activeFocus ? Theme.accent : Theme.border }
        }
        RowLayout {
            Layout.fillWidth: true
            NButton { text: 'Переглянути'; enabled: !Settings.pending && prompt.text.trim().length > 0 && prompt.text.length <= 4096; onClicked: root.inspect() }
            NButton {
                text: 'Код мого стилю'
                enabled: !Settings.pending
                onClicked: Settings.execute(['design', 'export'], (okay, data, error) => {
                    if (okay) { prompt.text = data.code; prompt.selectAll(); prompt.forceActiveFocus(); root.message = 'Скопіюй код Ctrl+C. Його можна вставити тут на іншому ПК.'; }
                    else root.message = error;
                })
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 92
            radius: root.preview.roundness
            color: root.preview.theme === 'dark' ? '#101112' : '#f0f0ed'
            border.color: Theme.border
            RowLayout {
                anchors.fill: parent
                anchors.margins: 18
                Text {
                    text: root.preview.clockStyle === 'dots' ? '● ●  :  ● ●' : '12:48'
                    font.family: Theme.mono
                    font.pixelSize: 22
                    color: root.preview.theme === 'dark' ? '#f4f4f0' : '#17181b'
                    Layout.fillWidth: true
                }
                Rectangle { width: 28; height: 28; radius: 14; color: root.preview.accent }
            }
        }
        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            Text {
                width: parent.width
                text: root.proposal ? (root.proposal.diff.length ? root.proposal.diff.map(row => (root.labels[row.key] || row.key) + ': ' + root.describe(row.before) + ' → ' + root.describe(row.after)).join('\n') : 'Стиль уже відповідає опису.') : 'Попередній перегляд не змінює налаштувань.'
                color: Theme.text
                font.family: Theme.mono
                font.pixelSize: 12
                wrapMode: Text.WrapAnywhere
                textFormat: Text.PlainText
            }
        }
        Caption { Layout.fillWidth: true; text: root.message; wrapMode: Text.WordWrap }
        RowLayout {
            NButton {
                objectName: 'nothing-design-apply'
                text: 'Застосувати'
                selected: true
                enabled: !Settings.pending && root.proposal !== null && root.proposal.diff.length > 0
                onClicked: Settings.execute(['design', 'apply', JSON.stringify(root.proposal)], (okay, data, error) => {
                    root.message = okay ? (data.warning || 'Готово. Стиль змінено; попередній можна повернути.') : error;
                    root.proposal = null;
                })
            }
            NButton {
                text: 'Повернути попередній'
                enabled: !Settings.pending
                onClicked: Settings.execute(['design', 'undo'], (okay, data, error) => { root.message = okay ? 'Попередній стиль повернуто.' : error; root.proposal = null; })
            }
        }
    }
}
