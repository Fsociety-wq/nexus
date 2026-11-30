import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../themes"

ColumnLayout {
    id: root
    property var values: ({})
    signal patchRequested(string key, var value)
    spacing: 6
    GridLayout {
        Layout.fillWidth: true
        columns: 3
        columnSpacing: 10
        Repeater {
            model: [
                {key:'theme',name:'Тема',names:['Темна','Світла'],values:['dark','light']},
                {key:'animations',name:'Рух',names:['Вимкнено','Плавний','Виразний'],values:['off','balanced','enhanced']},
                {key:'desktopMotif',name:'Тло',names:['Орбіта','Сітка','Чисте'],values:['orbit','grid','quiet']},
                {key:'clockStyle',name:'Годинник',names:['Крапковий','Звичайний'],values:['dots','plain']},
                {key:'iconStyle',name:'Іконки',names:['Крапкові','Контурні','Від програм'],values:['dots','symbolic','original']},
                {key:'panelPosition',name:'Панель',names:['Зверху','Знизу'],values:['top','bottom']}
            ]
            ColumnLayout {
                id: option
                required property var modelData
                Layout.fillWidth: true
                spacing: 2
                Caption { text: option.modelData.name }
                ComboBox {
                    id: choice
                    implicitHeight: 34
                    opacity: enabled ? 1 : .5
                    objectName: 'tweak-' + option.modelData.key
                    Layout.fillWidth: true
                    model: option.modelData.names
                    currentIndex: option.modelData.values.indexOf(root.values[option.modelData.key])
                    palette.button: Theme.hover
                    palette.buttonText: Theme.text
                    palette.text: Theme.text
                    palette.base: Theme.surface
                    palette.window: Theme.surface
                    palette.highlight: Theme.accent
                    background: Rectangle {
                        color: Theme.background
                        radius: Theme.smallCorner
                        border.color: choice.activeFocus ? Theme.accent : Theme.border
                    }
                    contentItem: Text {
                        text: choice.displayText
                        color: Theme.text
                        font.family: Theme.sans
                        font.pixelSize: 12
                        leftPadding: 12
                        rightPadding: 28
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                    indicator: Text {
                        text: '⌄'
                        color: Theme.muted
                        font.pixelSize: 17
                        x: choice.width-width-12
                        y: (choice.height-height)/2
                    }
                    onActivated: index => root.patchRequested(option.modelData.key,option.modelData.values[index])
                }
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        Caption { text: 'Кути · ' + root.values.roundness; Layout.fillWidth: true }
        NButton { text: '−'; Accessible.name: 'Менше заокруглення'; enabled: root.values.roundness > 12; onClicked: root.patchRequested('roundness',Math.max(12,root.values.roundness-2)) }
        NButton { text: '+'; Accessible.name: 'Більше заокруглення'; enabled: root.values.roundness < 32; onClicked: root.patchRequested('roundness',Math.min(32,root.values.roundness+2)) }
        Repeater {
            model: ['#ef655b','#91caff','#9cdeb9','#c7b5f4','#ffc39d']
            NButton {
                required property string modelData
                implicitWidth: 30; implicitHeight: 30
                Accessible.name: 'Акцент '+modelData
                selected: root.values.accent === modelData
                onClicked: root.patchRequested('accent',modelData)
                Rectangle { anchors.centerIn: parent; width: 14; height: 14; radius: 7; color: parent.modelData }
            }
        }
    }
}
