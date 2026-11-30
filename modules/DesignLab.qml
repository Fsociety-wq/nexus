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
    property bool tweaking: false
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
        Settings.execute(['design','presets'], (okay,data,error) => { if (okay) { catalog = data.presets; message = data.warning || ''; } else message = error; });
    }
    function adjust(key,value) {
        if (Settings.pending) return;
        const changes=Object.assign({},proposal?.changes || {});
        changes[key]=value;
        if (key === 'animations') changes.reducedMotion = value === 'off';
        Settings.execute(['design','preview',JSON.stringify({changes:changes,base:proposal?.base || null})],(okay,data,error) => {
            if (okay) { proposal=data.proposal; message='Це перегляд. Натисни «Застосувати», щоб змінити оформлення.'; }
            else message=error;
        });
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
                onPresetPicked: presetId => { prompt.text = (presetId.indexOf('local-') === 0 ? 'saved:' : 'preset:') + presetId; root.inspect(); }
                onRemovalRequested: presetId => Settings.execute(['design','remove',presetId],(okay,data,error) => { if (okay) { root.catalog=data.presets; root.message='Стиль видалено з галереї. Поточне оформлення збережене.'; } else root.message=error; })
                onCloseRequested: { root.browsing = false; prompt.forceActiveFocus(); }
            }
        }
    }
    ColumnLayout {
        visible: !root.browsing
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading { text: 'Редактор деталей'; Layout.fillWidth: true }
            NButton { objectName: 'nothing-save-style'; text: 'Зберегти'; enabled: !Settings.pending; onClicked: saveDialog.open() }
            NButton { glyph: 'close'; Accessible.name: 'Close Style lab'; onClicked: root.closeRequested() }
        }
        Caption {
            visible: !root.tweaking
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
            NButton { text: root.tweaking ? 'Опис словами' : 'Налаштувати'; selected: root.tweaking; onClicked: root.tweaking = !root.tweaking }
            Item { Layout.fillWidth: true }
        }
        StyleTweaks {
            visible: root.tweaking
            Layout.fillWidth: true
            Layout.preferredHeight: 164
            values: root.preview
            enabled: !Settings.pending
            onPatchRequested: (key,value) => root.adjust(key,value)
        }
        TextArea {
            visible: !root.tweaking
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
            visible: !root.tweaking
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
            Layout.preferredHeight: root.tweaking ? 72 : 92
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
                Repeater {
                    model: ['org.kde.dolphin','kitty','firefox']
                    AppIcon {
                        required property string modelData
                        desktopId: modelData
                        iconStyle: root.preview.iconStyle
                        dark: root.preview.theme === 'dark'
                        implicitWidth: 32; implicitHeight: 32
                    }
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
    Dialog {
        id: saveDialog
        objectName: 'nothing-save-dialog'
        title: 'Назви свій стиль'
        modal: true
        width: Math.min(400,root.width-24)
        anchors.centerIn: parent
        standardButtons: Dialog.Save | Dialog.Cancel
        onOpened: { styleName.text=''; styleName.forceActiveFocus(); }
        onAccepted: Settings.execute(['design','save',JSON.stringify({name:styleName.text,proposal:root.proposal})],(okay,data,error) => {
            if (okay) { root.catalog=data.presets; root.message='Стиль збережено в галереї «Мої». Оформлення не застосовується автоматично.'; }
            else root.message=error;
        })
        ColumnLayout {
            width: parent.width
            TextField { id: styleName; objectName: 'nothing-style-name'; Layout.fillWidth: true; maximumLength: 48; placeholderText: 'Мій вечірній стиль'; selectByMouse: true }
            Label { text: 'Збережеться поточний перегляд, без історії програм. Застосування залишається окремою дією.'; Layout.fillWidth: true; wrapMode: Text.WordWrap; textFormat: Text.PlainText }
        }
    }

}
