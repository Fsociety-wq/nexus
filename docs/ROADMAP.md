# Milestone gates

## 1 — Working foundation (current)

v0.1 standalone-session, basic notifications/power/locking/portal bootstrap have also been implemented for the first preview. Their native acceptance gate is still open.

Implemented: repository architecture; original theme/components; desktop/panel; desktop-entry launcher/search/favorites/recents/categories; minute clock; event-driven service indicators; Hyprland Lua config and shortcuts; persistent validated preferences; development launcher; local installer/session template; tests.

**Gate still open:** live nested Hyprland acceptance (layer placement, keyboard focus, workspace IPC, window activation, tray, audio, battery/network, monitor hotplug). The restricted development runner cannot access Unix/Wayland/D-Bus sockets. Current code must not be described as a fully verified desktop session until this gate passes.

## 2 — Desktop usability (basic pieces in v0.1 preview; incomplete)

- One freedesktop Notifications server per session, ownership check, notification history/grouping/actions and DND. Never compete with mako, dunst or another server.
- Service-backed NetworkManager/Bluetooth controls, microphone, supported brightness and power profiles; disabled or absent controls when unsupported.
- Local static PNG/JPG selection, owned cache, fit/dim controls, simple entrance fade and fallback are implemented in preview.8; native acceptance remains pending. Calendar popup and plain local notes are implemented in preview.9 with native acceptance pending. Per-output images, live wallpapers and a general desktop widget framework remain incomplete.
- Power/session actions via logind with capability checks and user confirmation.
- KDE Connect/Dolphin integration on Hyprland with portals and authentication-agent lifecycle established.

## 3 — Visual experience (not started)

- Dedicated settings application and complete validated schema/migrations.
- Desktop Mode / Developer Mode configuring Hyprland's floating/tiling workflow.
- Accessible window/workspace overview and multi-monitor settings.
- Off / Balanced / Enhanced motion presets applied consistently to shell and Hyprland; honor reduced motion.
- Modular clock/calendar/system/MPRIS/weather widgets, optional provider configuration, no background network traffic by default.

## 4 — Release candidate (not started)

- Actual Intel iGPU frame-time/idle CPU/RSS measurements; no performance claims from screenshots.
- Integration test matrix for live Wayland, unplug/replug, missing services and suspend/resume.
- Keyboard/screen-reader/contrast/scaling audit; secure locking/idle recovery.
- Arch PKGBUILD, install/upgrade/uninstall verification, desktop-session registration procedure and release documentation.

Do not advance milestone gates based on rendering screenshots or code completion alone.
