# Nothing Shell 0.1.0-preview.1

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
