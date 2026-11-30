pragma Singleton
import QtQuick
import Quickshell
import "../services"

Singleton {
    readonly property bool dark: Settings.values.theme === 'dark'
    readonly property color background: dark ? '#101112' : '#f0f0ed'
    readonly property color surface: dark ? '#1b1c1e' : '#ffffff'
    readonly property color hover: dark ? '#27292d' : '#e5e5e1'
    readonly property color border: dark ? '#343537' : '#cececa'
    readonly property color text: dark ? '#f4f4f0' : '#17181b'
    readonly property color muted: dark ? '#a5a7ad' : '#5e6067'
    readonly property color accent: Settings.values.accent
    readonly property int corner: Settings.values.roundness ?? 26
    readonly property int smallCorner: Math.max(8, Math.round(corner * .54))
    readonly property bool eco: Settings.values.performance === 'eco'
    readonly property int imageLimit: eco ? 2048 : 4096
    readonly property int easing: Settings.values.animations === 'enhanced' ? Easing.OutQuart : Easing.OutCubic
    readonly property bool motion: !eco && !Settings.values.reducedMotion && Settings.values.animations !== 'off'
    readonly property string sans: 'Noto Sans'
    readonly property string mono: 'DejaVu Sans Mono'
    readonly property int duration: !motion ? 0 : Settings.values.animations === 'enhanced' ? 240 : 150
}
