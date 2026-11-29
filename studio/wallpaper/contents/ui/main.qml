import QtQuick
import QtMultimedia
import org.kde.plasma.plasmoid
import "WallpaperLogic.js" as Logic

WallpaperItem {
    id: root
    property real leaseClock: Date.now()
    readonly property real autoPauseUntil: Number(root.configuration.AutoPauseUntil || 0)
    readonly property bool playbackPaused: root.configuration.Paused || root.autoPauseUntil > root.leaseClock
    Timer {
        interval: 1000; repeat: true; running: root.autoPauseUntil > root.leaseClock
        onTriggered: root.leaseClock = Date.now()
    }
    readonly property string selectedMode: root.configuration.Scene || "aurora"
    property int localHour: new Date().getHours()
    readonly property var queue: Logic.parseQueue(root.configuration.Source || "")
    property int queueIndex: 0
    readonly property var queueItem: queue.items.length ? queue.items[queueIndex % queue.items.length] : null
    readonly property string sceneMode: selectedMode === "daycycle" ? Logic.sceneAtHour(localHour) :
        selectedMode === "playlist" ? (queueItem ? queueItem.kind : "aurora") : selectedMode
    readonly property string fileSource: selectedMode === "playlist" ? (queueItem ? queueItem.source : "") : root.configuration.Source
    onQueueChanged: queueIndex = 0
    onSelectedModeChanged: queueIndex = 0
    onPlaybackPausedChanged: {
        if (root.playbackPaused) player.pause();
        else if (root.sceneMode === "video") player.play();
    }
    function advanceQueue() {
        if (!root.playbackPaused && root.queue.items.length > 1)
            root.queueIndex = (root.queueIndex + 1) % root.queue.items.length;
    }
    Timer {
        interval: 60000; repeat: true; running: root.selectedMode === "daycycle"
        onTriggered: root.localHour = new Date().getHours()
    }
    Timer {
        interval: root.queue.minutes * 60000; repeat: true
        running: root.selectedMode === "playlist" && root.queue.items.length > 1 && !root.playbackPaused
        onTriggered: root.advanceQueue()
    }
    Rectangle { anchors.fill: parent; color: "#080e23" }
    Scene {
        anchors.fill: parent
        visible: root.sceneMode !== "gif" && root.sceneMode !== "video" && root.sceneMode !== "image"
        mode: root.sceneMode
        speed: root.configuration.Speed
        paused: root.playbackPaused
    }
    Image {
        anchors.fill: parent
        source: root.sceneMode === "image" ? root.fileSource : ""
        visible: root.sceneMode === "image"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        autoTransform: true
        cache: false
    }
    AnimatedImage {
        anchors.fill: parent
        source: root.sceneMode === "gif" ? root.fileSource : ""
        fillMode: Image.PreserveAspectCrop
        playing: visible && !root.playbackPaused
        visible: root.sceneMode === "gif"
        asynchronous: true
        cache: false
    }
    VideoOutput {
        id: video
        anchors.fill: parent
        fillMode: VideoOutput.PreserveAspectCrop
        visible: root.sceneMode === "video"
    }
    MediaPlayer {
        id: player
        source: root.sceneMode === "video" ? root.fileSource : ""
        videoOutput: video
        loops: MediaPlayer.Infinite
        playbackRate: root.configuration.Speed
        onMediaStatusChanged: {
            if (mediaStatus === MediaPlayer.LoadedMedia && !root.playbackPaused) play();
        }
    }
}
