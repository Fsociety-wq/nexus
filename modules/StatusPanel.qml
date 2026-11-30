import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

ColumnLayout {
    id: root
    signal closeRequested
    spacing: 18
    RowLayout {
        Heading {
            text: 'Звук і підключення'
        }
        Item {
            Layout.fillWidth: true
        }
        NButton {
            glyph: 'close'
            Accessible.name: 'Закрити системну панель'
            onClicked: root.closeRequested()
        }
    }
    Caption {
        text: SystemStatus.network + (SystemStatus.connection ? ' · ' + SystemStatus.connection : '')
        Layout.fillWidth: true
        font.pixelSize: 14
    }
    Caption {
        text: SystemStatus.hasBattery ? 'Заряд · ' + SystemStatus.batteryPercent + '%' : 'Акумулятор недоступний'
        Layout.fillWidth: true
    }
    Caption {
        text: 'Гучність звуку'
        font.pixelSize: 14
    }
    RowLayout {
        Layout.fillWidth: true
        NButton {
            text: SystemStatus.muted ? 'Увімкнути звук' : 'Без звуку'
            enabled: SystemStatus.audioReady
            onClicked: SystemStatus.toggleMute()
        }
        Slider {
            Layout.fillWidth: true
            from: 0
            to: 1
            value: SystemStatus.volume
            enabled: SystemStatus.audioReady
            onMoved: SystemStatus.setVolume(value)
            Accessible.name: 'Гучність звуку'
        }
        Caption {
            text: SystemStatus.audioReady ? Math.round(SystemStatus.volume * 100) + '%' : 'Недоступно'
        }
    }
    Caption {
        text: 'Стан пристроїв оновлюється автоматично. Недоступні служби позначено окремо; сповіщення й дії сеансу відкриваються кнопками панелі.'
        Layout.fillWidth: true
    }
    Item {
        Layout.fillHeight: true
    }
}
