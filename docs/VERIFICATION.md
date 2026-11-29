# Foundation verification record

Date: 2026-11-29. This record distinguishes executed tests from pending integration work.

## Available dependencies

Inspected installed versions: Hyprland 0.57.2, Quickshell 0.3.2, Qt 6.12.1. The host session reports KDE Wayland. The restricted execution environment does not expose a GPU render node and denies connecting to the parent Wayland/D-Bus sockets or binding a new Unix socket.

Quickshell emits an additional upstream warning: it was built against Qt 6.12.0 while the runtime is Qt 6.12.1. Its offscreen components ran during tests, but this warning should be resolved by updating/rebuilding Quickshell before acceptance on the real desktop. The project has not modified installed packages.

## Executed checks

`python3 -m unittest discover -s tests -v`: **30 tests collected, 29 passed, 1 skipped**.

- Default JSON agrees with the backend schema; missing version-1 fields receive defaults.
- Invalid types/ranges/unknown schema versions are rejected.
- Corrupt JSON remains intact until explicit reset, which saves a backup.
- Failed atomic replacement preserves the previous settings and cleans staging files.
- Concurrent setting changes do not lose unrelated fields; settings permissions are 0600.
- GIO really launches a temporary fixture program. Quoted arguments and an absent file field code are handled; `$(touch SHOULD_NOT_EXIST)` arrives as a literal argument, not shell execution. Missing/invalid desktop IDs fail.
- **Actual Quickshell/QML runtime:** real launcher, desktop, panel, preferences and status components load in an offscreen FloatingWindow. Search, categories, NoDisplay filtering, favorite persistence, recent launch recording, light palette and reduced-motion changes are asserted. The fixture application is launched through the same GIO path as the UI.
- Local install into a temporary prefix containing spaces; installed wrapper dry-run; edited files preserved on uninstall; existing-file conflicts and manifest traversal rejected.
- Actual `Hyprland --verify-config -c hypr/hyprland.lua` reports `config ok`.
- Every QML file parses through Qt 6's `qmlformat` tool.
- Actual QtTest key events in the Quickshell window assert arrows, Page Up/Down, Enter/Escape, Ctrl+D and Ctrl+1/2/3. This verifies component input handlers offscreen, not Wayland focus delivery.
- Failed desktop launch keeps the launcher open; successful launch closes exactly once. Queued launch/theme/privacy changes retain order; invalid settings and malformed replies preserve the last valid state, release the queue and recover.
- The configuration lock times out without changing the file, then accepts a subsequent write after release.
- A real popup module load failure can retry into a valid Preferences module and unload/reload successfully.
- `doctor --json` runs a minimal actual Quickshell probe, detects missing readiness markers and Qt build warnings, enforces supported minimum versions, and avoids exporting settings/history.
- An actual disposable child ignoring SIGTERM is terminated by bounded escalation; the launcher cancellation test uses isolated executable fixtures. Nested environments remove parent bus/activation tokens and keep paths with spaces intact.
- The explicit shell-restart command is checked with isolated fake Quickshell endpoints: every command targets this repository, and invoking it from a parent environment without Hyprland is refused. Live restart behavior is still pending.
- The real QML panel is laid out at widths 480, 640, 800, 1024, 1280, 1920 and 3840 logical pixels in both clock formats. Synthetic fixtures provide 24 tray entries, 24 favorites and maximum-length battery/volume indicators. Controls remain within the panel bounds; active workspace 8 stays visible/selected. These fixtures test geometry, not real system services.
- QtTest mouse interaction on an actual favorite shortcut really launches the GIO fixture program. Clock visibility, 12/24-hour preference and panel preferences persist. A 300-pixel-high preferences view can scroll to its bottom reset control.
- The real workspace picker handles a missing compositor. With a controller fixture, clicking workspace 10 and pressing key 7 requests the expected numeric dispatcher and closes the picker. Native workspace switching is still part of live acceptance.
- Old version-1 settings gain the new panel/clock defaults without any read-time rewrite. Invalid clock formats and non-boolean visibility settings are rejected.
- The renamed Nothing Shell config reads the previous default `nexus-shell` config without rewriting it and copies validated settings only on an explicit save. Legacy `nexusctl` and `NEXUS_CONFIG_HOME` remain usable.
- The Unix socket capability test is skipped with an explicit reason; it is not a pass for nested Wayland.

The regular `qmllint` type checker also reports imported Quickshell backend/typeinfo limitations (e.g. PanelWindow is uncreatable without a selected platform backend). We do not claim a clean `qmllint` result. Static parsing and executed component tests are separate checks.

A real `scripts/dev` attempt exited at `dbus-run-session`: `Failed to bind socket … Operation not permitted`. Hyprland and the shell therefore did not start a live nested session. `scripts/test-nested` reports a skip (exit 77) before starting anything when this capability is unavailable.

## Rendered components

These are captures of the actual shared QML components in the offscreen test harness, not mockups and not evidence of a live compositor session:

- [Dark launcher](screenshots/dark-launcher.png)
- [Light preferences](screenshots/light-preferences.png)
- [Dark preferences](screenshots/dark-preferences.png)

Unavailable hardware/service indicators in those captures are intentional. They are not filled with invented data.

## Live M1 acceptance gate — still pending

Run from an ordinary KDE Wayland terminal:

```sh
./scripts/nothing-start --check
./scripts/test-nested
./scripts/dev
```

The automated live smoke test checks a new nested compositor, shell readiness/IPC, discovered desktop entries and workspace switching. Then verify manually:

- [ ] KDE stays functional while nested Hyprland is open and after exit.
- [ ] Desktop remains below apps; panel reserves space; fullscreen behavior is correct.
- [ ] Super+Ctrl+R restarts only this Nothing Shell shell and leaves the compositor/apps running.
- [ ] Launcher opens by button and shortcut; keyboard focus goes to search; Up/Down/Enter, Tab and Escape work; outside click closes the popup and releases input.
- [ ] Launch Kitty and Dolphin; app focus stays inside the nested session, working directories/Terminal entries behave properly, and the running-window buttons activate their windows.
- [ ] Workspace clicks/shortcuts and floating/fullscreen toggles work against this compositor, not the parent desktop.
- [ ] Network, audio/microphone services, battery and tray report actual live state. Exercise mute/volume and tray context menus on available devices.
- [ ] Active workspace strip and full picker remain correct on each monitor, including workspaces 6–10; crowded tray stays usable.
- [ ] Favorite app shortcuts launch into the nested session; 12/24-hour clocks and optional visibility update correctly.
- [ ] Top/bottom and height settings reposition the panel without stale exclusive zones.
- [ ] Add/remove a nested output; panels follow screens, unplugging a popup's display closes it, and the shell stays responsive.
- [ ] Dark/light palette, reduced motion, font scale and contrast remain readable on the target Intel iGPU.
- [ ] Measure idle CPU/RSS and animation frame times on that hardware; no numerical performance claim has been made yet.
- [ ] Exit cleanly without leaving this launch's shell/compositor processes behind.

Only after this gate passes should Milestone 1 be called fully functional and verified. No login entry has been registered with SDDM and no system service has been enabled.


## v0.1 standalone-preview additions

Component tests now also cover the in-memory notification model/action dispatch/DND/history bound, loading the real notification and session panels in Quickshell, nested-session power guards, confirmation requirements, private-bus-only companion startup and existing-owner avoidance. Notification objects and logind calls are fixtures in these tests; no real notification bus, physical suspend/reboot, PAM unlock or portal screencast was exercised.

Two independent release builds produce the same archive SHA-256, excluding personal configuration/caches/Git. The generated PKGBUILD parses in Bash and its actual `makepkg --printsrcinfo` metadata was generated. `nothing-start --session --check` reports all required session companions present and Hyprland's Lua validator reports `config ok`. No Arch package or system-session file has been installed by the agent.

Desktop Studio integration adds four tests for checksum/tamper checks, archive traversal rejection, lazy UI/no automatic launch and explicit registration confirmation. Its full suite is run separately from this standalone project. Native session acceptance remains open: this release is marked preview rather than stable.

Final preview validation: standalone suite 30 tests (29 passed, 1 Unix-socket capability skip); Desktop Studio suite 101 tests (100 passed, 1 D-Bus capability skip). A legacy Dotline flow test was isolated from real user appearance backups; no live appearance state is written by that test.
