import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"

Rectangle {
    id: root
    property var controller: Media.controller
    readonly property var player: controller.active
    property bool compact: false
    property int positionTick: 0
    readonly property bool tracking: visible && !!player && player.isPlaying && player.positionSupported
    readonly property real position: { const tick=positionTick;return player && player.positionSupported ? Math.max(0,Number(player.position)||0) : 0; }
    readonly property real length: player && player.lengthSupported && Number.isFinite(player.length) ? Math.max(0,player.length) : 0
    function stamp(seconds) {
        const n=Math.max(0,Math.floor(Number(seconds)||0));
        return Math.floor(n/60)+':'+(n%60).toString().padStart(2,'0');
    }
    implicitWidth: 360
    implicitHeight: compact ? 218 : 390
    radius: Theme.corner;color:Theme.surface;border.color:Theme.border
    Timer { interval:1000;repeat:true;running:root.tracking;onTriggered:++root.positionTick }
    ColumnLayout {
        anchors.fill: parent;anchors.margins:16;spacing:10
        DotRecord { visible: !root.compact;playing:!!root.player && root.player.isPlaying;Layout.alignment:Qt.AlignHCenter;Layout.preferredWidth:120;Layout.preferredHeight:120 }
        Text { objectName:'nothing-media-title'; text:String(root.player?.trackTitle || 'Нічого не грає').slice(0,512);textFormat:Text.PlainText;color:Theme.text;font.family:Theme.sans;font.pixelSize:root.compact?16:20;elide:Text.ElideRight;Layout.fillWidth:true }
        Caption { text:String(root.player?.trackArtist || root.player?.identity || 'Запусти MPRIS-сумісний програвач').slice(0,256);maximumLineCount:1;elide:Text.ElideRight;Layout.fillWidth:true }
        RowLayout {
            Layout.fillWidth:true
            NButton { objectName:'nothing-media-previous';text:'◀';Accessible.name:'Попередній трек';enabled:!!root.player && root.player.canControl && root.player.canGoPrevious;onClicked:root.controller.perform('previous',root.player) }
            NButton { objectName:'nothing-media-toggle';text:root.player?.isPlaying?'Ⅱ':'▶';Accessible.name:root.player?.isPlaying?'Пауза':'Відтворити';selected:true;enabled:!!root.player && root.player.canControl && root.player.canTogglePlaying;onClicked:root.controller.perform('toggle',root.player) }
            NButton { objectName:'nothing-media-next';text:'▶▶';Accessible.name:'Наступний трек';enabled:!!root.player && root.player.canControl && root.player.canGoNext;onClicked:root.controller.perform('next',root.player) }
            Item { Layout.fillWidth:true }
            NButton { text:'↝';Accessible.name:'Випадковий порядок';selected:!!root.player && root.player.shuffle;enabled:!!root.player && root.player.canControl && root.player.shuffleSupported;onClicked:root.controller.perform('shuffle',root.player) }
        }
        Slider {
            id: seek;objectName:'nothing-media-seek';Layout.fillWidth:true
            from:0;to:Math.max(1,root.length);stepSize:5
            function syncPosition() {if (!pressed) value=Math.min(to,root.position);}
            Component.onCompleted: syncPosition()
            onToChanged: Qt.callLater(syncPosition)
            Connections {
                target: root
                function onPositionChanged() {seek.syncPosition();}
            }
            enabled:!!root.player && root.player.canControl && root.player.canSeek && root.player.positionSupported && root.length>0
            Accessible.name:'Позиція треку'
            property var dragPlayer:null
            property double dragTrack:0
            onPressedChanged: {
                if (pressed) {dragPlayer=root.player;dragTrack=root.player?.uniqueId || 0;}
                else {root.controller.seek(value,dragPlayer,dragTrack);dragPlayer=null;}
            }
            onMoved: if (!pressed) root.controller.seek(value,root.player,root.player?.uniqueId)
        }
        Caption { text:root.stamp(seek.pressed?seek.value:root.position)+' / '+(root.length>0?root.stamp(root.length):'—');font.family:Theme.mono }
        Item { Layout.fillHeight:true }
    }
}
