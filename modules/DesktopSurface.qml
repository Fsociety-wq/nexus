import QtQuick
import QtQuick.Layouts
import Quickshell
import "../themes"
import "../services"
import "../services/PanelLayout.js" as PanelLayout
import "../components"

Rectangle {
    id: desktop
    color: Theme.background
    readonly property bool imageLoaded: wallpaper.loaded
    readonly property color clockInk: wallpaper.loaded ? '#f4f4f0' : Theme.text
    readonly property color clockMuted: wallpaper.loaded ? '#e0e0dc' : Theme.muted
    readonly property bool clockVisible: clockBlock.visible
    // Static vector geometry: no continuous wallpaper animation or shader polling.
    Canvas {
        anchors.fill: parent
        property string motif: Settings.values.desktopMotif
        onMotifChanged: requestPaint()
        property color lineColor: Theme.border
        onLineColorChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const c = getContext('2d');
            c.reset();
            if (motif === 'quiet') return;
            if (motif === 'grid') {
                c.fillStyle = lineColor;
                const step = Math.max(36, Math.min(width, height) / 18);
                for (let y = step; y < height; y += step)
                    for (let x = step; x < width; x += step) {
                        c.beginPath(); c.arc(x, y, 1, 0, Math.PI * 2); c.fill();
                    }
                return;
            }
            c.strokeStyle = lineColor;
            c.lineWidth = 1;
            const cx = width * .72, cy = height * .56, r = Math.min(width, height) * .3;
            c.beginPath();
            c.arc(cx, cy, r, -Math.PI * .75, Math.PI * .75);
            c.stroke();
            c.beginPath();
            c.arc(cx, cy, r * .76, -Math.PI * .75, Math.PI * .75);
            c.stroke();
            c.fillStyle = lineColor;
            for (let y = 0; y < 12; y++)
                for (let x = 0; x < 15; x++) {
                    c.beginPath();
                    c.arc(cx - r * .65 + x * 18, cy - r * .45 + y * 18, 1, 0, Math.PI * 2);
                    c.fill();
                }
        }
    }
    Rectangle {
        width: 10
        height: 10
        radius: 5
        color: Theme.accent
        x: parent.width * .72
        y: parent.height * .28
    }
    WallpaperImage {
        id: wallpaper
        anchors.fill: parent
        source: Settings.wallpaperUrl
        fit: Settings.values.wallpaperFit
        dim: Settings.values.wallpaperDim
    }
    Rectangle {
        visible: wallpaper.loaded && clockBlock.visible
        x: clockBlock.x-20; y: clockBlock.y-20
        width: clockBlock.width+40; height: clockBlock.height+40
        radius: Theme.corner
        color: '#b00c0d0f'
        border.color: '#30ffffff'
    }
    ColumnLayout {
        id: clockBlock
        visible: Settings.values.showDesktopClock
        anchors.left: parent.left
        anchors.leftMargin: Math.max(40, parent.width * .065)
        anchors.verticalCenter: parent.verticalCenter
        spacing: 16
        Caption {
            color: desktop.clockMuted
            text: 'N O T H I N G   /   S H E L L'
            font.family: Theme.mono
            font.pixelSize: 13
        }
        DotClock {
            ink: desktop.clockInk
            visible: Settings.values.clockStyle !== 'plain'
            text: Qt.formatDateTime(clock.date, PanelLayout.timePattern(Settings.values.clockFormat))
            Layout.preferredWidth: Math.min(400, desktop.width * .38)
            Layout.preferredHeight: Math.min(108, desktop.width * .105)
        }
        Text {
            visible: Settings.values.clockStyle === 'plain'
            text: Qt.formatDateTime(clock.date, PanelLayout.timePattern(Settings.values.clockFormat))
            color: desktop.clockInk
            font.family: Theme.mono
            font.pixelSize: Math.min(92, desktop.width * .085)
            font.weight: Font.Light
        }
        Caption {
            color: desktop.clockMuted
            text: Qt.formatDateTime(clock.date, 'dddd, d MMMM')
            font.pixelSize: 16
        }
        Rectangle {
            color: Theme.accent
            Layout.preferredWidth: 42
            Layout.preferredHeight: 3
            radius: 2
        }
        Caption {
            color: desktop.clockMuted
            text: 'SPACE TO THINK.\nSUPER + SPACE  /  APPLICATIONS'
            font.family: Theme.mono
            lineHeight: 1.7
            font.pixelSize: 10
        }
    }
    AudioGlyph {
        visible: Settings.values.glyphEnabled
        width: Math.min(Settings.values.glyphSize,desktop.width*.34); height: width
        anchors.right: parent.right; anchors.rightMargin: 32
        anchors.top: parent.top; anchors.topMargin: Settings.values.panelHeight+36
    }
    Loader {
        active: Settings.values.showMediaWidget
        anchors.right: parent.right;anchors.rightMargin:32
        anchors.bottom:parent.bottom;anchors.bottomMargin:Settings.values.panelHeight+32
        width:Math.min(360,desktop.width-64);height:218
        sourceComponent: MediaCard { compact:true }
    }
    FocusDial {
        visible: Settings.values.showFocusWidget
        width: Math.min(220, desktop.width * .25); height: width
        anchors.right: parent.right; anchors.rightMargin: Math.max(32,desktop.width*.08)
        anchors.verticalCenter: parent.verticalCenter
    }
    SystemClock {
        id: clock
        enabled: Settings.values.showDesktopClock
        precision: SystemClock.Minutes
    }
    Caption {
        color: desktop.clockMuted
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 30
        text: '01 / ' + Settings.releaseVersion
        font.family: Theme.mono
        font.pixelSize: 10
    }
}
