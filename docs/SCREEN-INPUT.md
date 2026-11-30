# Screen and input controls

Open Settings → Екран і введення. These are early, scoped controls for Nothing Shell, not a replacement for every Hyprland configuration option.

## Display preview

Select an advertised mode and scale, click Перевірити режим, then Залишити within 15 seconds. Closing the panel without confirmation lets the independent worker attempt restoration. The timeout starts only after a compositor-state check. Changes last until compositor reload/logout; there is no automatic mode application at next login. Only a single normal SDR display can be edited. Other setups are shown read-only.

Rollback restores the previous resolution, refresh, scale and position. This is not a color-profile or advanced monitor-rule editor. Do not use it to manage HDR, custom color calibration, mirrors or monitor layouts. The worker cannot recover from a compositor hang, an unavailable device/socket or forced termination of the worker itself. Native hardware acceptance is still required.

If the screen is unreadable, wait for the timeout first. If restoration fails, restart the Nothing Shell compositor session through your normal login/recovery path. Keep a working KDE session entry available. Transaction status records live beside shell settings in display-preview; they contain no credentials.

## Input

Input changes persist in ~/.config/nothing-shell/input.json, or the explicitly configured Nothing Shell profile directory. Nested development uses its own profile. The file is validated before every apply and at startup. There is no raw command/Lua field. Layout switching never takes Super+Space away from the launcher.

A malformed/oversized/symlinked input profile is preserved; startup uses built-in defaults. To recover, leave the shell, preserve or rename that input.json yourself, then start the session again. Do not delete KDE/Hyprland settings. The general shell appearance reset does not reset this separate file. Per-device custom rules outside this shell are not managed here.
