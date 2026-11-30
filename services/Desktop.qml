pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

Singleton {
    readonly property bool connected: Hyprland.monitors.values.length > 0
    readonly property var windows: Hyprland.toplevels.values
    readonly property var workspaces: Hyprland.workspaces.values
    readonly property var active: Hyprland.focusedWorkspace
    function workspaceFor(screen) {
        if (screen) {
            const monitor = Hyprland.monitorFor(screen);
            if (monitor && monitor.activeWorkspace)
                return monitor.activeWorkspace;
        }
        return active;
    }
    function workspace(number) {
        if (!connected || !Number.isInteger(number) || number < 1 || number > 10)
            return;
        Hyprland.dispatch(Hyprland.usingLua ? 'hl.dsp.focus({workspace=' + number + '})' : 'workspace ' + number);
    }
    function toggleFullscreen() {
        if (!connected || !windows.some(window => window.activated)) return;
        Hyprland.dispatch(Hyprland.usingLua ? "hl.dsp.window.fullscreen({action='toggle',mode='fullscreen',layout_aware=false})" : 'fullscreen 0');
    }
    readonly property bool hasActiveWindow: connected && windows.some(window => window.activated)
    function windowAction(action) {
        if (!hasActiveWindow) return false;
        const lua = {
            floating: "hl.dsp.window.float({action='toggle'})",
            split: "hl.dsp.layout('togglesplit')",
            pseudo: "hl.dsp.window.pseudo()",
            maximized: "hl.dsp.window.fullscreen({action='toggle',mode='maximized'})"
        };
        const legacy = {floating:'togglefloating',split:'togglesplit',pseudo:'pseudo',maximized:'fullscreen 1'};
        if (action === 'fullscreen') { toggleFullscreen(); return true; }
        if (!Object.prototype.hasOwnProperty.call(lua,action)) return false;
        Hyprland.dispatch(Hyprland.usingLua ? lua[action] : legacy[action]);
        return true;
    }
    function activate(window) {
        if (window && window.wayland)
            window.wayland.activate();
    }
}
