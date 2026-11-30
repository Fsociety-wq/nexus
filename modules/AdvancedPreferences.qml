import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Item {
    id: root
    signal pageRequested(string page)
    signal closeRequested
    ColumnLayout {
        anchors.fill: parent
        spacing: 12
        RowLayout {
            Heading {
                text: 'Додаткові параметри'
            }
            Item {
                Layout.fillWidth: true
            }
            NButton {
                glyph: 'close'
                Accessible.name: 'Close preferences'
                onClicked: root.closeRequested()
            }
        }
        ScrollView {
            id: scroller
            objectName: 'nothing-preferences-scroll'
            palette.window: Theme.surface
            palette.base: Theme.background
            palette.button: Theme.hover
            palette.buttonText: Theme.text
            palette.text: Theme.text
            palette.highlight: Theme.accent
            palette.highlightedText: '#161616'
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ScrollBar.vertical: NScrollBar {
                objectName: 'nothing-options-scrollbar'
                parent: scroller
                x: scroller.width - width
                y: 0
                height: scroller.height
            }
            rightPadding: 12
            ColumnLayout {
                width: scroller.availableWidth
                spacing: 12
                Caption {
                    text: 'NOTHING SHELL / ' + Settings.releaseVersion
                    font.family: Theme.mono
                }
                NButton {
                    text: 'Світло, фокус і швидкі плитки'
                    Layout.fillWidth: true
                    onClicked: root.pageRequested('calendar')
                }
                NButton {
                    text: 'Nothing Studio · усі інструменти кастому'
                    Layout.fillWidth: true
                    enabled: !Apps.launching
                    onClicked: Apps.launch(Apps.entries.find(app => Apps.idOf(app)==='nothing-studio'))
                }
                NButton {
                    text: 'Шпалери · власне зображення'
                    Layout.fillWidth: true
                    onClicked: root.pageRequested('wallpapers')
                }
                NButton {
                    text: 'Пошук відкритих вікон · Super+Tab'
                    Layout.fillWidth: true
                    onClicked: root.pageRequested('windows')
                }
                NButton {
                    text: 'Сполучення клавіш · Super+F1'
                    Layout.fillWidth: true
                    onClicked: root.pageRequested('shortcuts')
                }
                NButton {
                    text: 'Оформлення · готові стилі'
                    Layout.fillWidth: true
                    onClicked: root.pageRequested('design')
                }
                RowLayout {
                    Layout.fillWidth: true
                    Caption {
                        text: 'Theme'
                        Layout.fillWidth: true
                    }
                    NButton {
                        text: 'Dark'
                        selected: Theme.dark
                        onClicked: Settings.setValue('theme', 'dark')
                    }
                    NButton {
                        text: 'Light'
                        selected: !Theme.dark
                        onClicked: Settings.setValue('theme', 'light')
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    Caption {
                        text: 'Accent'
                        Layout.fillWidth: true
                    }
                    Repeater {
                        model: ['#ef655b', '#91caff', '#9cdeb9', '#c7b5f4', '#ffc39d']
                        NButton {
                            required property string modelData
                            implicitWidth: 36
                            selected: Settings.values.accent === modelData
                            Accessible.name: 'Accent ' + modelData
                            onClicked: Settings.setValue('accent', modelData)
                            Rectangle {
                                anchors.centerIn: parent
                                width: 16
                                height: 16
                                radius: 8
                                color: parent.modelData
                            }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    Caption {
                        text: 'Panel'
                        Layout.fillWidth: true
                    }
                    NButton {
                        text: 'Top'
                        selected: Settings.values.panelPosition === 'top'
                        onClicked: Settings.setValue('panelPosition', 'top')
                    }
                    NButton {
                        text: 'Bottom'
                        selected: Settings.values.panelPosition === 'bottom'
                        onClicked: Settings.setValue('panelPosition', 'bottom')
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    Caption {
                        text: 'Panel height'
                        Layout.fillWidth: true
                    }
                    SpinBox {
                        from: 48
                        to: 80
                        value: Settings.values.panelHeight
                        onValueModified: Settings.setValue('panelHeight', value)
                        Accessible.name: 'Panel height'
                    }
                }
                CheckBox {
                    text: 'Show favorite app shortcuts on wide panels'
                    checked: Settings.values.showPinnedApps
                    onToggled: Settings.setValue('showPinnedApps', checked)
                    palette.windowText: Theme.text
                }
                CheckBox {
                    text: 'Show date on wide panels'
                    checked: Settings.values.showPanelDate
                    onToggled: Settings.setValue('showPanelDate', checked)
                    palette.windowText: Theme.text
                }
                RowLayout {
                    Layout.fillWidth: true
                    Caption {
                        text: 'Clock format'
                        Layout.fillWidth: true
                    }
                    NButton {
                        text: '24-hour'
                        selected: Settings.values.clockFormat === '24h'
                        onClicked: Settings.setValue('clockFormat', '24h')
                    }
                    NButton {
                        text: '12-hour'
                        selected: Settings.values.clockFormat === '12h'
                        onClicked: Settings.setValue('clockFormat', '12h')
                    }
                }
                CheckBox {
                    text: 'Show the large desktop clock'
                    checked: Settings.values.showDesktopClock
                    onToggled: Settings.setValue('showDesktopClock', checked)
                    palette.windowText: Theme.text
                }
                RowLayout {
                    Layout.fillWidth: true
                    Caption {
                        text: 'Interface motion'
                        Layout.fillWidth: true
                    }
                    Repeater {
                        model: ['off', 'balanced', 'enhanced']
                        NButton {
                            required property string modelData
                            text: modelData
                            selected: Settings.values.animations === modelData
                            onClicked: Settings.setValue('animations', modelData)
                        }
                    }
                }
                CheckBox {
                    text: 'Reduce motion'
                    checked: Settings.values.reducedMotion
                    onToggled: Settings.setValue('reducedMotion', checked)
                    palette.windowText: Theme.text
                }
                CheckBox {
                    text: 'Remember recently used applications'
                    checked: Settings.values.rememberRecents
                    onToggled: Settings.setValue('rememberRecents', checked)
                    palette.windowText: Theme.text
                }
                Caption {
                    text: 'These preferences are stored only for Nothing Shell. Window animations are configured separately by Hyprland.'
                    Layout.fillWidth: true
                }

                Caption {
                    text: Settings.error
                    visible: Settings.error !== ''
                    Layout.fillWidth: true
                    color: Theme.accent
                }
                NButton {
                    objectName: 'nothing-preferences-reset'
                    text: 'Reset shell preferences (keeps a backup)'
                    onClicked: Settings.reset()
                }
            }
        }
    }
}
