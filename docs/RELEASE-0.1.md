# Nothing Shell 0.1.0-preview.19

This first preview can be launched as an independent Hyprland login session. It also remains testable as a nested window alongside KDE. It is not a stable release candidate: live Wayland, PAM locking, portal/screencast and hardware acceptance remain pending in this restricted development environment.

Implemented in this version:

- Desktop layer, adaptive panel, launcher, favorites, workspace picker, clock, audio/status and tray integrations, themes and validated preferences.
- Standalone `nothing-session` entry using a private D-Bus session; no default-session change, Plasma startup or per-user systemd activation-environment changes.
- Session-local polkit agent and GTK/Hyprland portal processes. A pidfd ties companion lifetime to this compositor. Existing portal bus owners are not replaced.
- Explicit original hyprlock configuration and Super+L; no password collection by Nothing Shell itself. Authentication is handled by installed hyprlock/PAM.
- Basic freedesktop notifications through Quickshell on this shell's private bus: in-memory history up to 50, app sorting, actions, dismiss/clear, DND and popups. No images, inline reply, notification sounds or disk history are advertised.
- Capability-checked logind session actions. Destructive actions require confirmation; physical power/reboot/suspend are disabled in nested sessions.
- Reproducible release archive, SHA-256 manifest and a local-source Arch PKGBUILD.
- Desktop Studio integration with the bundled version, checksum verification, nested test, local installation/removal and an explicit Polkit-confirmed SDDM registration step.

Build artifacts:

```sh
./scripts/build-release
```

`dist/` contains the source tarball, `release.json`, SHA-256 sidecar and generated PKGBUILD. The source bundle deliberately excludes Git metadata, development settings/logs, Python caches and the optional repository `studio/` companion, so it cannot recursively embed its own bundled release. The Git checkout can contain both projects.

Install alongside Plasma (user level):

```sh
./scripts/check-deps --session
./scripts/install-local
```

The installer stages `~/.local/share/wayland-sessions/nothing-shell.desktop` and `~/.local/bin/nothing-session`. SDDM registration is a separate administrator-approved step. Desktop Studio can perform that single-file registration after explaining it and obtaining confirmation; this development run does not register it automatically.

For an Arch package, put the generated PKGBUILD beside its source tarball and review/build with `makepkg`. Package installation registers the supplied Wayland entry through the normal package manager and does not change SDDM's default selection. No package was installed by the agent.

Known limits: comprehensive Wi-Fi/Bluetooth UI, a complete settings app, automatic idle locking/suspend, overview, full Desktop/Developer profiles, GTK styling and broad accessibility/performance certification remain future work. The first preview's notification model and power guards are component-tested; its real D-Bus delivery and hardware operations still require live acceptance.

Suspend is intentionally disabled in v0.1 until secure lock-before-sleep handoff is verified; the shell does not claim an automatic locking policy. Explicit lock, logout, reboot and poweroff remain capability-guarded.


## preview.2 visual update

- 21 original symbolic icons, including application categories, notifications and lock; no vendor assets.
- Circular app tiles for recognized desktop IDs, original-icon fallback for other apps.
- Original 3×5 dot clock, including 12-hour AM/PM label, no added fonts or polling.
- Launcher rows are recycled during scrolling rather than recreated for every new visible result.
- Softer shared corners and neutral surfaces in both themes.
- Event-driven card/toast entrance and button feedback. Live Reduced Motion changes stop and settle the reveal.
- Added real-QML regression coverage for known/unknown app identities, clock rendering, themes and motion cancellation.

Native Wayland, frame timing and hardware acceptance remain pending. No new performance benchmark is claimed.


## preview.3 · Style lab and startup recovery

- Offline text recipes, four presets, precise preview, atomic apply and guarded one-step undo. This is a deterministic grammar, not an AI model.
- Portable validated appearance capsules, symbolic/original icon choice, dotted/plain clock, orbit/grid/quiet background and adjustable corners.
- Bidirectional menu transitions, rapid-toggle continuity and immediate keyboard-focus release; Super+Shift+Space opens Style lab.
- Validated Hyprland appearance initialization and bounded, session-scoped live update requests; actual compositor behavior awaits native testing.
- Login-manager command compatibility fix for simple paths, early failure logs and nonfatal optional companion diagnostics.
- Verified local upgrade with rollback copy; Studio can inspect the last log and request a confirmed repair of the recognized previous system session entry.

The inspected login-manager journal returned to an existing KDE VT without starting Nothing Shell. Fully end the KDE session before selecting the independent shell. System registration changes require separate administrator confirmation and are not made by a local upgrade.


## preview.4 · Hyprland compatibility

- Super+Q launches Kitty; Super+C closes the focused window, matching the installed Hyprland example. Super+Enter remains a terminal alias.
- Added Super+R launcher, Super+P pseudo, Super+J split, special workspace keys, workspace wheel and standard media keys. Super+M opens the confirmed session menu instead of immediately ending the compositor.
- No user Hyprland config is overwritten or executed. Keyboard layout bind resolution is explicit.
- Companion Studio: opt-in/automatically selected native Hyprland mode via a small source-built LayerShellQt bridge, per-output top-layer surfaces with no keyboard interactivity or exclusive space, and ordinary studio windows.
- Runtime 30 FPS / 24 FPS for 4K framebuffer sizes (including HiDPI), without rewriting the stored user FPS. Optional fullscreen autopausing reads Hyprland instead of installing a KWin watcher; no Plasma wallpaper pause requests in Hyprland.
- Native cursor ornament tracking is disabled in this mode because ordinary Wayland clients do not get global pointer coordinates. KDE-specific appearance features still require Plasma.

The bridge API and configuration are tested offscreen; actual Wayland placement, input pass-through, frame pacing and physical key delivery remain unverified in this execution sandbox. No measured FPS improvement is claimed.


## preview.5 · Diagnostics and key guide

- Super+F1 / Preferences opens the lazy, scrollable keyboard guide.
- Studio shows active versus configured next-launch overlay mode and runs a bounded, on-demand read-only Hyprland check.
- Overlay preferences now scroll, including on smaller displays and when a diagnostic report is expanded.
- Native bridge integrity records detect damaged caches and trigger a rebuild. Library identity changes also invalidate the cache.
- Added regressions for damaged-cache repair, diagnostic privacy/no mutations and actual diagnostic-process completion in the preferences UI.

No system files or services are changed by diagnostics. Missing build tools can prevent a cache repair; errors remain explicit and compatibility mode is available. Live compositor acceptance remains pending.


## preview.6 · Preset gallery and fullscreen

- 24 complete original appearance recipes with an on-demand gallery, static previews, search, light/dark/reduced-motion filters, keyboard selection and explicit apply/undo.
- Names and Ukrainian aliases work in the existing offline phrase parser; `preset:<id>, additional description` supports predictable preset selection plus adjustments.
- All recipes are complete over the appearance allowlist, preventing hidden-widget and reduced-motion settings from leaking into the next recipe. Personal app history, favorites and DND are preserved.
- True fullscreen: Super+F / Super+F11, with an explicit fullscreen mode and layout awareness disabled. Super+F11 requests bypass of app shortcut inhibition; it does not bypass screen locking.
- Maximized: Super+Shift+F. Existing application F11/Alt+Enter behavior is not bound globally.
- Newly mapped top layers stay below an already-fullscreen window. This does not suppress overlay-layer notifications or alter an application's internal graphics settings.

Tests cover every recipe's validation, uniqueness, preview/apply/undo, capsule roundtrip, aliases and custom adjustments; real QML tests cover gallery loading, filtering and keyboard preview without automatic apply. Native Lua parsing and recorded bind actions/options are verified. Live game and physical key behavior remain pending.


## preview.7 · Personal styles and manual editing

- Compact manual controls create drafts for theme, motion, motif, clock, icons, panel position, accent and corners; Apply remains explicit.
- Save the preview or current appearance under a name. Personal recipes are complete, bounded to 32, separate from config, and shown under My styles.
- UUID identifiers and fixed storage paths keep names as data; style keys are allowlisted and file/schema limits validated. Saving does not apply the draft or include personal app history.
- Deletion is confirmed in the gallery and preserves the previous library. A malformed library is preserved and the built-in 24-style catalog stays available with a warning.
- Added a fullscreen control to wide panels, using the existing active-window compositor action; keyboard controls remain available when fullscreen hides the panel.

Tests cover manual keyboard editing, preview-without-apply, save/dialog flow, personal gallery selection, delete cancellation/confirmation, corrupted data, duplicate names, limits and stale previews. Live compositor and physical fullscreen-button behavior remain pending.


## preview.8 · Local static wallpapers

- Local PNG/JPG selection through a QML file picker, bounded standard-library header/chunk validation and a content-addressed private profile copy.
- Fill/Fit/Stretch, dim slider (commit on release or keyboard step), optional desktop clock and a readable backing over photos.
- Shared per-screen image component with asynchronous loading, bounded requested texture size, EXIF auto-transform and reduced-motion-aware entrance fade. All screens use the same configured image.
- Original motif fallback, explicit reset and confirmed cleanup of inactive managed cache copies; originals and KDE settings are untouched.
- Partial-v1 configs gain wallpaper defaults. Personal recipes and capsules exclude photos/paths, and style switching preserves the current wallpaper.

The validator checks PNG structure/CRC and common JPEG header dimensions, not every compressed pixel stream; Qt decode failures fall back to the motif. No new dependency or service is introduced. Tests cover byte limits, dimensions, corrupt/unsupported files, URLs, symlinks, cache limits/cleanup, copy permissions, originals, write failure and actual QML image loading/dim/clear controls. Native Wayland file picker, multi-monitor/GPU behavior remain pending.


## preview.9 · Calendar and local notes

- Panel clock opens the lazy Calendar/Notes page; status controls remain available from audio/network/battery buttons.
- Monday-first local month grid, selected date, month/today navigation and day/week keyboard navigation. Date arithmetic tested around leap years, year edges and DST.
- One plain-text profile note, lazy load, explicit Ctrl+S/button save, singleton-backed in-memory draft across page unloads and confirmed discard/reload.
- Revision-checked atomic writes, 8192 editor-character bound, private file permissions and previous-save restoration with a before-restore backup.
- No persistent helper process, account integration, events/reminders, network sync or automatic note polling. Unsaved drafts do not survive shell restart/exit.

Notes remain separate from settings/styles/releases. Corrupt/oversized/unsupported files and symlinks are rejected and preserved. Real QML tests cover input and lifecycle; live panel focus and compositor interaction remain pending.


## preview.10 · Adapted workflows and window search

- Searchable local key guide (Super+F1), inspired by JaKooLit's searchable keybind workflow.
- Repeating keyboard resizing inspired by ML4W: Super+Shift+arrows (40), Super+Ctrl+Shift+arrows (10). Original independent bindings, no imported setup scripts or theme assets.
- Native QML window picker (Super+Tab), with title/application search, current-workspace filtering and explicit @workspace queries.
- Stable object-based selection during updates, null/closed/disconnected guards and popup keyboard release before activation. No title/query history or screenshots of window contents.
- Sources and implementation boundaries are linked in README. Existing user/compositor configuration is not replaced.

Recorded Lua action/option checks, native config parsing, pure query tests and real QML selection/search/disconnection scenarios are verified. Actual Wayland focus/physical resizing remain pending. Offscreen picker screenshots use clearly documented demonstration data from the test harness, not proof of live window management.

## preview.11 · Dot-matrix icons

23 original circle-based symbols in two contrast variants. The manual style editor previews application icons before applying; dotted, outline and application-original modes remain selectable. Signal includes the new pack. Existing preferences and user files are preserved. Configuration/capsule round trips and Qt SVG rendering are covered by tests. Live compositor appearance remains unverified.

## preview.12 · Focus, tiles and lighter effects

Session-local focus countdown, optional desktop dot-ring, panel completion indicator, quick appearance/accent/DND tiles, safe favorite-app tiles and fixed active-window actions. Clock → Фокус / Плитки, or Settings → Фокус і швидкі плитки. Eco mode caps wallpaper decode dimensions and disables interface motion immediately; compositor shadow/motion changes apply next login. Existing preferences remain intact, including the chosen animation preset. Countdown state is not persisted and completion is visual. Timer, migration, real QML tile interactions and session environment are tested; native Wayland focus/tiling and performance measurements remain pending.

## preview.13 · Audio-reactive desktop light and bundled Studio

Original arcs/bars/dot-matrix visualizer, output-monitor CAVA/PipeWire integration (8 bands, max 20 fps), smoothing, size/opacity/color controls, disabled by default. Capture stops when disabled, in eco mode or with reduced/no motion. No microphone fallback, audio storage or network. Error/retry UI for missing or stalled backends. Tested with synthetic PCM and controlled QML process fixtures; live PipeWire routing remains unverified.

The customization Studio is shipped with the shell and discoverable in Applications, Settings, quick tiles and the light panel. It opens in its own normal Qt window, with a fixed argv, separate preferences and existing single-instance handling. The shell-install archive is excluded from its own embedded payload to prevent recursion. Native effect backend support remains subject to its dependency checker and live session tests. Existing KDE settings are preserved.

## preview.14 · Music and responsive tools

Native Quickshell MPRIS discovery, auto/manual player choice, capability-guarded transport/shuffle/volume/seek, optional compact desktop player and original dot-record artwork. Position timers run only for visible playing cards. Track/player changes invalidate in-progress seeks; metadata stays plain text and is not persisted or fetched from the network. Clock → Музика, or the music button on wide panels.

Focus tools now scroll on short windows; audio-light capture stops if every screen is disconnected. Configuration defaults remain backward-compatible. Qt/QML fixture tests cover controls, five-second keyboard seeking, hidden timers and disconnects. Live external-player D-Bus acceptance remains pending.

## preview.15 · Usability reset

A focused settings home replaces the large mixed list. Appearance is now a guided selection → preview → explicit Apply flow, with six featured styles, all recipes through the gallery and guarded undo after an apply. Details/phrase editing, Studio and reset remain in advanced paths. Back navigation is available between shell pages. Main launcher/session/status labels are Ukrainian. No personal settings are migrated away or reset.

This does not resolve the native-session reliability gaps: Wi-Fi/Bluetooth configuration, display/input settings and lock-before-sleep still require implementation/testing. Daily-driver readiness is not claimed. UI tests exercise the real preview/apply/undo flow and basic navigation; live Wayland acceptance remains pending.

## preview.16 · Everyday connections

Native NetworkManager Wi-Fi controls: visible networks/search, radio, open/known/Personal-PSK connections, direct password handling, disconnect, error/timeout and hardware-block states. Scanning follows panel visibility. Native BlueZ controls cover adapter power and already-paired devices only; full PIN/pairing remains incomplete, with optional external manager integration. No service/package installation or automatic connection changes occur. Network profiles and credentials remain NetworkManager's responsibility.

Actual QML fixture tests cover controller guards and user flows without touching real radios. Real system-bus authorization and hardware behavior remain unverified. This is not a daily-driver readiness claim.

## preview.17 · Screen and input settings

Input preferences apply explicitly and persist separately from KDE: allowlisted layouts/switches, pointer sensitivity and touchpad options. The launcher validates the saved profile again on startup and never evaluates environment-provided Lua.

Experimental session-only display mode/scale controls support a single normal SDR output. A 15-second independent transaction worker attempts rollback on timeout, parent/UI exit or apply failure; confirmation uses a private token and compositor-instance match. Multi-monitor, HDR/10-bit, mirrors and rotation are read-only. Recovery is best effort when compositor/device access fails. No saved display mode is automatically applied at login.

Tests cover real helper processes with fake compositor responses, parent-exit rollback, input persistence, native Lua parsing and QML interaction. Live hardware acceptance and sleep-lock integration are still pending.

## preview.18 · Secret NO

Super+Ctrl+N: focused-screen popup with original vector Stirner portrait and large NO, auto-closing after 4.2 seconds or immediately on Escape/click. No sound, flashing, downloads or preferences. Standard reduced-motion behavior is preserved. New shortcut requires a fresh compositor session. QML dismissal/asset loading and configuration checks passed; native Wayland shortcut delivery remains unverified.

## preview.19 · Everyday sound controls

Native output/microphone selection, level/mute and a collapsed-by-default application playback mixer. Preferred-device hints are distinguished from confirmed current defaults; request timeout and disconnect states are explicit. Input selection/level never unmutes a microphone automatically. The controls do not capture or meter audio. Stream metadata is bound only for an expanded mixer, and writes are capped at 100%.

Actual QML fixture tests cover routing, microphone and playback controls, stale drag targets, missing nodes and server failures. Real PipeWire/WirePlumber behavior and hardware routing remain pending acceptance. No system service or real audio state was modified by development tests.
