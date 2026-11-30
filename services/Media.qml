pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Mpris

Singleton {
    readonly property var controller: state
    MediaController { id: state; players: Mpris.players.values }
}
