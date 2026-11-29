pragma Singleton
import QtQuick
import Quickshell
import "../services"

Singleton {
    readonly property bool dark: Settings.values.theme === 'dark'
    readonly property color background: dark ? '#0c0d0f' : '#f0f0ed'
    readonly property color surface: dark ? '#191b1e' : '#ffffff'
    readonly property color hover: dark ? '#27292d' : '#e5e5e1'
    readonly property color border: dark ? '#36383d' : '#cececa'
    readonly property color text: dark ? '#f4f4f0' : '#17181b'
    readonly property color muted: dark ? '#a5a7ad' : '#5e6067'
    readonly property color accent: Settings.values.accent
    readonly property string sans: 'Noto Sans'
    readonly property string mono: 'DejaVu Sans Mono'
    readonly property int duration: Settings.values.reducedMotion || Settings.values.animations === 'off' ? 0 : Settings.values.animations === 'enhanced' ? 240 : 150
}
