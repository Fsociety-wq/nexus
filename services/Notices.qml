pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Notifications

Singleton {
    id: root
    readonly property bool enabled: Quickshell.env('NOTHING_SHELL_PRIVATE_BUS') === '1'
    property var items: []
    property int toastId: -1
    property double toastUntil: 0
    readonly property var latest: !Settings.values.doNotDisturb && Date.now() < toastUntil ? items.find(row => row.id === toastId) || null : null
    readonly property var grouped: items.slice().sort((a, b) => a.app.localeCompare(b.app) || b.created - a.created)
    function receive(notification) {
        const id = notification.id;
        const same = items.find(row => row.id === id && row.ref === notification);
        notification.tracked = true;
        const now = Date.now(), timeout = notification.expireTimeout;
        const row = {
            id: id,
            app: String(notification.appName || 'Application').slice(0, 120),
            summary: String(notification.summary || '').slice(0, 300),
            body: String(notification.body || '').slice(0, 2000),
            ref: notification,
            created: now,
            transient: !!notification.transient,
            expires: timeout === 0 || notification.urgency === 2 ? 0 : now + (timeout > 0 ? Math.min(timeout, 3600000) : 8000)
        };
        const previous = items.filter(item => item.id !== id);
        if (previous.length >= 50) {
            const old = previous.pop();
            if (old.ref)
                old.ref.dismiss();
        }
        items = [row].concat(previous);
        if (!same)
            notification.closed.connect(() => root.closed(id, notification));
        if (!Settings.values.doNotDisturb) {
            toastId = id;
            toastUntil = now + 6000;
        }
    }
    function closed(id, source) {
        if (source && !items.some(row => row.id === id && row.ref === source))
            return;
        items = items.filter(row => row.id !== id || !row.transient).map(row => row.id === id ? Object.assign({}, row, {
                summary: String(row.ref?.summary || row.summary).slice(0, 300),
                body: String(row.ref?.body || row.body).slice(0, 2000),
                ref: null
            }) : row);
        if (toastId === id)
            toastId = -1;
    }
    function dismiss(id) {
        const row = items.find(item => item.id === id);
        if (row?.ref)
            row.ref.dismiss();
        items = items.filter(item => item.id !== id);
        if (toastId === id)
            toastId = -1;
    }
    function clear() {
        for (const row of items.slice())
            if (row.ref)
                row.ref.dismiss();
        items = [];
        toastId = -1;
    }
    function invoke(id, index) {
        const row = items.find(item => item.id === id);
        if (!row?.ref || index < 0 || index >= row.ref.actions.length)
            return;
        row.ref.actions[index].invoke();
    }
    Loader {
        active: root.enabled
        sourceComponent: Component {
            NotificationServer {
                keepOnReload: false
                bodySupported: true
                bodyMarkupSupported: false
                bodyHyperlinksSupported: false
                actionsSupported: true
                persistenceSupported: true
                imageSupported: false
                onNotification: notification => root.receive(notification)
            }
        }
    }
    Timer {
        interval: 500
        repeat: true
        running: root.toastId !== -1 || root.items.some(row => row.ref && row.expires > 0)
        onTriggered: {
            const now = Date.now();
            if (now >= root.toastUntil)
                root.toastId = -1;
            for (const row of root.items.slice())
                if (row.ref && row.expires > 0 && now >= row.expires)
                    row.ref.expire();
        }
    }
}
