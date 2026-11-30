import QtQuick
import QtQuick.Layouts
import Quickshell
import "../themes"

Item {
    id: frame
    property url moduleSource
    property bool active: true
    readonly property var item: content.item
    readonly property bool failed: content.status === Loader.Error
    property bool canGoBack:false
    signal backRequested
    signal pageRequested(string page)
    signal closeRequested
    function retry() {
        content.active = false;
        Qt.callLater(() => content.active = Qt.binding(() => frame.active));
    }
    NButton {visible:frame.canGoBack;text: "‹ Назад";onClicked:frame.backRequested()}
    Loader {
        id: content
        anchors.fill: parent
        anchors.topMargin:frame.canGoBack?44:0
        active: frame.active
        source: frame.moduleSource
        onLoaded: {
            if (item && item.closeRequested)
                item.closeRequested.connect(() => frame.closeRequested());
            if (item && item.pageRequested)
                item.pageRequested.connect(page => frame.pageRequested(page));
        }
    }
    ColumnLayout {
        anchors.fill: parent
        visible: frame.failed
        spacing: 16
        Heading {
            text: 'This panel could not load'
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }
        Caption {
            text: 'The shell is still running. Retry this panel or close it and inspect the Nothing Shell log. Run scripts/doctor for startup diagnostics.'
            Layout.fillWidth: true
        }
        RowLayout {
            NButton {
                text: 'Retry panel'
                onClicked: frame.retry()
            }
            NButton {
                text: 'Close'
                onClicked: frame.closeRequested()
            }
        }
        Item {
            Layout.fillHeight: true
        }
    }
}
