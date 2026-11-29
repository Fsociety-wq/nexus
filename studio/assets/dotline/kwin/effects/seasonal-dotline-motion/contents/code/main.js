// SPDX-License-Identifier: MIT
// Original Dotline transitions; KWin ScriptedEffect API.
"use strict";
const dotline = {
    load() {
        this.duration = animationTime(Math.max(60, Math.min(600, Number(effect.readConfig("Duration", 240)) || 240)));
        this.distance = Math.max(0, Math.min(40, Number(effect.readConfig("Distance", 16)) || 0));
        this.scale = Math.max(0.9, Math.min(1, Number(effect.readConfig("Scale", 0.97)) || 1));
    },
    eligible(w, closing) {
        if (effects.hasActiveFullScreenEffect || !w.visible || !w.managed || w.fullScreen ||
            w.lockScreen || w.outline || w.popupWindow || w.desktopWindow || w.dock ||
            !(w.normalWindow || w.dialog) || (closing && w.skipsCloseAnimation)) return false;
        const cls = String(w.windowClass || "");
        if (/ksmserver|ksplash|logout-greeter/.test(cls)) return false;
        if (/plasmashell|spectacle/.test(cls) && !w.hasDecoration) return false;
        return !effect.isGrabbed(w, closing ? Effect.WindowClosedGrabRole : Effect.WindowAddedGrabRole);
    },
    run(w, closing) {
        if (!this.eligible(w, closing)) return;
        if (w.dotlineAnimation) { cancel(w.dotlineAnimation); delete w.dotlineAnimation; }
        const distance = this.distance * (w.dialog ? 0.65 : 1);
        const values = [
            {type: Effect.Opacity, from: closing ? 1 : 0, to: closing ? 0 : 1},
            {type: Effect.Scale, from: closing ? 1 : this.scale, to: closing ? this.scale : 1},
            {type: Effect.Translation, from: {value1: 0, value2: closing ? 0 : distance},
             to: {value1: 0, value2: closing ? -distance * 0.5 : 0}}
        ];
        w.dotlineAnimation = animate({window: w, duration: Math.round(this.duration * (closing ? 0.75 : 1)),
            curve: closing ? QEasingCurve.InCubic : QEasingCurve.OutCubic, animations: values});
    },
    stop(w, role) {
        if ((role === Effect.WindowAddedGrabRole || role === Effect.WindowClosedGrabRole) &&
            w.dotlineAnimation && effect.isGrabbed(w, role)) {
            cancel(w.dotlineAnimation); delete w.dotlineAnimation;
        }
    }
};
dotline.load();
effect.configChanged.connect(() => dotline.load());
effects.windowAdded.connect(w => dotline.run(w, false));
effects.windowClosed.connect(w => dotline.run(w, true));
effects.windowDataChanged.connect((w, role) => dotline.stop(w, role));
effect.animationEnded.connect((w, id) => {
    if (w.dotlineAnimation) {
        w.dotlineAnimation = w.dotlineAnimation.filter(value => value !== id);
        if (!w.dotlineAnimation.length) delete w.dotlineAnimation;
    }
});
