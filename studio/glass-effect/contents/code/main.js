/* SPDX-License-Identifier: MIT */
/* global effect, effects, set, cancel, Effect */
"use strict";
var glass = {
    active: 0.94,
    inactive: 0.86,
    windows: new Map(),
    clear: function (w) {
        var id = glass.windows.get(w);
        if (id !== undefined) cancel(id);
        glass.windows.delete(w);
    },
    update: function (w) {
        glass.clear(w);
        // Leave panels, desktop icons, the overlay and fullscreen apps alone.
        if (w.fullScreen || !(w.normalWindow || w.dialog || w.utility)) return;
        var opacity = w === effects.activeWindow ? glass.active : glass.inactive;
        if (opacity >= 1) return;
        var id = set({window: w, duration: 1, animations: [
            {type: Effect.Opacity, from: opacity, to: opacity}
        ]});
        glass.windows.set(w, id);
    },
    track: function (w) {
        if (w.windowFullScreenChanged) {
            w.windowFullScreenChanged.connect(function () { glass.update(w); });
        }
        glass.update(w);
    },
    refresh: function () {
        effects.stackingOrder.forEach(glass.update);
    },
    configure: function () {
        glass.active = Math.max(.65, Math.min(1, effect.readConfig("ActiveOpacity", 94) / 100));
        glass.inactive = Math.max(.65, Math.min(1, effect.readConfig("InactiveOpacity", 86) / 100));
        glass.refresh();
    }
};
effects.windowAdded.connect(glass.track);
effects.windowClosed.connect(glass.clear);
effects.windowActivated.connect(glass.refresh);
effect.configChanged.connect(glass.configure);
effects.stackingOrder.forEach(glass.track);
glass.configure();
// These opacity animations belong to this effect. KWin removes them on unload,
// restoring each window's original opacity without a persistent window rule.
