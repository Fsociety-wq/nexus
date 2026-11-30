pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: root
    property var values: ({
            theme: 'dark',
            accent: '#ef655b',
            panelPosition: 'top',
            panelHeight: 60,
            animations: 'balanced',
            reducedMotion: false,
            doNotDisturb: false,
            showPinnedApps: true,
            showDesktopClock: true,
            showPanelDate: true,
            clockFormat: '24h',
            desktopMotif: 'orbit',
            clockStyle: 'dots',
            iconStyle: 'symbolic',
            roundness: 26,
            glyphEnabled: false, glyphStyle: 'arcs', glyphColor: 'white', glyphSize: 260, glyphOpacity: 55,
            showMediaWidget: false,
            performance: 'balanced',
            showFocusWidget: false,
            wallpaper: '',
            wallpaperFit: 'fill',
            wallpaperDim: 25,
            favorites: [],
            recents: [],
            rememberRecents: true
        })
    property string wallpaperUrl: ''
    property string releaseVersion: 'development'
    property string error: ''
    property bool appearanceUndoAvailable: false
    property bool loaded: false
    readonly property bool pending: worker.running || activeRequest !== null || queue.length > 0
    property var queue: []
    property var activeRequest: null
    property string response: ''
    property string failure: ''
    readonly property string helper: (Quickshell.env('NOTHING_SHELL_ROOT') || Quickshell.env('NEXUS_ROOT')) + '/scripts/nothingctl'

    function setValue(key, value) {
        execute(['config', 'set', key, JSON.stringify(value)]);
    }
    function reset() {
        execute(['config', 'reset']);
    }
    function refresh() {
        execute(['config', 'get']);
    }
    // A single queue serializes launching/history and preferences. An older launch
    // response must never replace a newer theme/privacy/favorites response.
    function execute(args, callback) {
        queue = queue.concat([
            {
                args: args,
                done: callback || null
            }
        ]);
        pump();
    }
    function pump() {
        if (worker.running || activeRequest !== null || !queue.length)
            return;
        activeRequest = queue[0];
        queue = queue.slice(1);
        response = '';
        failure = '';
        worker.command = ['python3', helper].concat(activeRequest.args);
        worker.running = true;
    }
    function finish(code) {
        const request = activeRequest;
        if (!request)
            return;
        let data = {};
        let okay = false;
        try {
            const parsed = JSON.parse(response);
            if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed))
                throw new Error('Response is not an object.');
            data = parsed;
            if (data.releaseVersion)
                releaseVersion = data.releaseVersion;
            const expected = request.args[0] === 'devices' ? !!data.devices : request.args[0] === 'studio' ? data.launched === true : request.args[0] === 'launch' ? data.launched === true : request.args[0] === 'design' ? !data.error : request.args[0] === 'notes' ? !!data.notes : !!data.config;
            okay = code === 0 && !data.error && expected && !failure;
            if (!okay)
                throw new Error(failure || data.error || 'Command failed (' + code + ').');
            if (data.config) {
                values = data.config;
                wallpaperUrl = data.wallpaperUrl || '';
            }
            if (request.args[0]==='design' && request.args[1]==='apply') appearanceUndoAvailable=true;
            if (request.args[0]==='design' && request.args[1]==='undo' || request.args[0]==='config' && request.args[1]==='reset') appearanceUndoAvailable=false;
            error = data.warning || '';
        } catch (e) {
            error = failure || data.error || 'Nothing Shell: ' + e;
            console.warn('NOTHING_SHELL_SETTINGS: ' + error);
        }
        loaded = true;
        activeRequest = null;
        try {
            if (request.done)
                request.done(okay, data, error);
        } finally {
            Qt.callLater(pump);
        }
    }
    Process {
        id: worker
        stdout: StdioCollector {
            onStreamFinished: root.response = text
        }
        onExited: (code, status) => root.finish(code)
    }
    Timer {
        interval: root.activeRequest?.args[0] === 'launch' ? 15000 : 10000
        running: worker.running
        onTriggered: {
            root.failure = 'Operation timed out. Your previous settings are preserved.';
            worker.signal(9);
        }
    }
    Component.onCompleted: refresh()
}
