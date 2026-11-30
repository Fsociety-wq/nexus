import QtQuick
import Quickshell
import "../themes"
import "../services"

// Original symbolic artwork for common apps. Unknown apps keep their own icon
// so similar-looking launch targets remain identifiable.
Rectangle {
    id: root
    property string desktopId: ''
    property string appIcon: ''
    property string iconStyle: Settings.values.iconStyle
    property bool dark: Theme.dark
    readonly property string symbol: {
        if (root.iconStyle === 'original') return '';
        const id = desktopId.toLowerCase().replace(/\.desktop$/, '');
        const groups = {
            folder: ['org.kde.dolphin', 'org.gnome.nautilus', 'thunar'],
            code: ['kitty', 'com.mitchellh.ghostty', 'org.kde.konsole', 'code', 'codium', 'org.kde.kate'],
            globe: ['firefox', 'org.mozilla.firefox', 'chromium', 'google-chrome', 'brave-browser'],
            music: ['spotify', 'org.kde.elisa', 'org.gnome.rhythmbox3'],
            video: ['vlc', 'mpv', 'io.mpv.mpv'],
            image: ['org.kde.gwenview', 'org.kde.krita', 'gimp'],
            chat: ['org.telegram.desktop', 'telegramdesktop', 'discord', 'signal'],
            settings: ['systemsettings', 'org.kde.systemsettings'],
            document: ['libreoffice-writer', 'org.kde.okular'],
            game: ['steam', 'com.valvesoftware.steam']
        };
        for (const key in groups)
            if (groups[key].indexOf(id) >= 0) return key;
        return '';
    }
    implicitWidth: 42
    implicitHeight: 42
    radius: width / 2
    color: Theme.background
    border.width: 1
    border.color: Theme.border
    Image {
        anchors.centerIn: parent
        width: Math.round(parent.width * .57)
        height: width
        sourceSize.width: width
        sourceSize.height: height
        source: root.symbol ? '../assets/icons/' + root.symbol + (root.iconStyle === 'dots' ? '-dots' : '') + (root.dark ? '-dark.svg' : '-light.svg')
            : (root.appIcon.length > 0 && Quickshell.hasThemeIcon(root.appIcon)) ? Quickshell.iconPath(root.appIcon)
            : '../assets/icons/grid' + (root.iconStyle === 'dots' ? '-dots' : '') + '-' + (root.dark ? 'dark' : 'light') + '.svg'
    }
}
