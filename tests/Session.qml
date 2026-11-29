import QtQuick
import Quickshell
import "../services"
import "../modules"

ShellRoot {
    id: root
    property int stage: 0
    property int attempts: 0
    property int invoked: 0
    function check(value, message) {
        if (!value) {
            console.error('NOTHING_SESSION_FAIL ' + message);
            Qt.exit(1);
            throw new Error(message);
        }
    }
    function notification(id) {
        const callbacks = [];
        return {
            id: id,
            tracked: false,
            appName: 'Fixture',
            summary: 'A <plain> title',
            body: 'Message',
            transient: false,
            urgency: 1,
            expireTimeout: 0,
            actions: [
                {
                    text: 'Open',
                    invoke: () => root.invoked++
                }
            ],
            closed: {
                connect: fn => callbacks.push(fn)
            },
            dismiss: () => callbacks.forEach(fn => fn()),
            expire: () => callbacks.forEach(fn => fn())
        };
    }
    FloatingWindow {
        visible: true
        implicitWidth: 700
        implicitHeight: 700
        Loader {
            id: page
            anchors.fill: parent
            source: '../modules/NotificationCenter.qml'
        }
        Timer {
            interval: 100
            running: true
            repeat: true
            onTriggered: {
                root.attempts++;
                if (root.attempts > 80) {
                    root.check(false, 'timeout ' + root.stage);
                    return;
                }
                if (!Settings.loaded || Settings.pending || page.status !== Loader.Ready)
                    return;
                if (root.stage === 0) {
                    root.check(!Notices.enabled, 'test must not claim notification bus');
                    Notices.receive(root.notification(1));
                    Notices.invoke(1, 0);
                    root.check(root.invoked === 1, 'notification action');
                    root.check(Notices.items.length === 1 && Notices.latest.id === 1, 'tracked notification and toast');
                    Notices.receive(root.notification(1));
                    root.check(Notices.items.length === 1, 'replacement does not duplicate history');
                    Notices.dismiss(1);
                    root.check(Notices.items.length === 0, 'dismiss');
                    Settings.setValue('doNotDisturb', true);
                    root.stage = 1;
                } else if (root.stage === 1) {
                    for (let i = 2; i < 58; i++)
                        Notices.receive(root.notification(i));
                    root.check(Notices.items.length === 50 && Notices.latest === null, 'bounded history and DND');
                    Notices.clear();
                    root.check(Notices.items.length === 0, 'clear history');
                    page.source = '../modules/SessionPanel.qml';
                    root.stage = 2;
                } else if (root.stage === 2) {
                    // The fixture has no Hyprland signature; power actions must stay disabled.
                    if (page.item.caps.logout === undefined)
                        return;
                    root.check(!page.item.caps.logout && !page.item.caps.poweroff, 'missing session guards');
                    console.log('NOTHING_SESSION_PASS notifications actions DND history power-guards');
                    Qt.quit();
                }
            }
        }
    }
}
