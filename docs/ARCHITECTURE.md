# Foundation architecture

The root `shell.qml` is the Quickshell configuration entry. Imports stay beneath its directory; this is required for Quickshell's path interception/reload handling. `shell/Main.qml` owns per-screen `PanelWindow` instances. Backgrounds use the Background layer and no keyboard focus; panels use Top with an exclusive zone; popups use Overlay and exclusive keyboard focus only while visible. Hot-unplug closes a popup attached to the removed screen and chooses a remaining screen.

`services/Settings.qml` serializes short-lived settings and app-launch `nothingctl` calls using argv arrays. This prevents late history snapshots from overwriting newer UI preferences. Explicit launch-success/failure signals close the launcher only after a successful parsed response. A history-write failure after a successful launch is returned as a warning. It publishes validated config returned by the helper. Python checks types/ranges/version and uses bounded flock acquisition, same-directory atomic replace and 0600 file permissions. Corruption is reported, not silently overwritten. No app command, search query or arbitrary setting is interpreted by a shell.

`services/Apps.qml` discovers applications through Quickshell DesktopEntries. GIO performs actual desktop-file launch because Quickshell 0.3.2's DesktopEntry.execute documentation says it ignores terminal requests and field codes. `nothing/launch.py` calls GDesktopAppInfo/GAppInfo directly through the system GLib libraries. Child process launch errors are returned as JSON. Recent-app recording happens after successful launch and is optional; no titles, commands or search terms are logged. Disabling recent history clears it. Favorites remain explicit user choices.

Hyprland bindings use its native Lua dispatcher syntax. Workspace activation uses the Quickshell Hyprland service; running-window activation uses the corresponding Wayland toplevel handle. No polling of `hyprctl clients` is needed. Theme tokens are QML singleton properties. Each icon is an original line SVG supplied in light/dark foreground variants; unknown application icons use the original grid icon.

The system panel binds directly to Quickshell PipeWire/UPower/Networking services. No simulated battery/volume/network values are shown when unavailable. The StatusNotifier watcher runs only as part of this shell; the nested developer bus is separate from KDE. The v0.1 preview instantiates one Quickshell notification provider only on a Nothing Shell-owned private bus. Nested tests have their own bus; shell-only use does not claim an arbitrary existing desktop bus.

Failure boundaries: unavailable hardware services leave the rest of the UI running; settings and app subprocesses report errors in the UI; each popup is lazy-loaded behind a ModuleFrame that offers retry/close on load failure; screen lifecycle is model driven. QML syntax errors still prevent a module from loading and should be caught by parser/runtime tests. The launch supervisor waits without periodic polling and performs bounded TERM/KILL cleanup on its owned compositor group. `restart-shell` offers an explicit user-triggered recovery command for this Quickshell configuration; it is not an automatic crash-loop supervisor. A compositor crash is not masked as success.

Sources used to match installed APIs:

- [Quickshell 0.3.2 DesktopEntry](https://quickshell.org/docs/v0.3.2/types/Quickshell/DesktopEntry/)
- [Quickshell 0.3.2 Hyprland](https://quickshell.org/docs/v0.3.2/types/Quickshell.Hyprland/Hyprland/)
- [Hyprland Lua configuration](https://wiki.hypr.land/configuring/)
- [GIO desktop app info](https://docs.gtk.org/gio-unix/ctor.DesktopAppInfo.new.html)
- [Hyprland 0.57.2 compositor lifecycle](https://github.com/hyprwm/Hyprland/blob/v0.57.2/src/Compositor.cpp)


Panel layout policy is isolated in `services/PanelLayout.js`; clock formatting is shared with the desktop surface. `BarContent` defaults to real Desktop, Apps and SystemStatus data, while exposing explicit model inputs for dense offscreen geometry fixtures. Fixture data is never enabled in the production entry. `WorkspacePicker` is lazy-loaded through the same ModuleFrame as the other popup panels and delegates numeric switching to the existing compositor service. Native display focus and per-monitor workspace behavior still need live acceptance.


v0.1 lifecycle: `nothing-start --session` starts Hyprland under `dbus-run-session`, without importing display variables into the user's systemd manager. Its start hook launches companions after the Wayland socket is available. `session-services` holds a pidfd for that compositor and stops only the processes it started when it exits. The portal chooser configuration is supplied through this launch's XDG_CONFIG_DIRS, not written into the user's existing preferences. `nothing/actions.py` validates action names and session kind, checks logind capabilities, requires confirmation for destructive actions and invokes D-Bus using argv lists.

Notification text is rendered as plain text. History is bounded in memory and never written into configuration. Actions reference only live native notification objects; expired/dismissed records cannot invoke them. Popups have no keyboard grab and the center uses the existing lazy overlay. DND suppresses popups without losing in-memory history. These code paths are component-tested; protocol delivery, portals and PAM are still gated on live verification.
