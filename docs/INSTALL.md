# Installation alongside KDE

## Dependencies (manual, no automatic installation)

Review `scripts/check-deps` and run `scripts/doctor` for a capability report. On Arch/EndeavourOS, the initial package plan is:

```sh
sudo pacman -S --needed hyprland quickshell qt6-declarative qt6-wayland glib2 dbus kitty dolphin
```

This command modifies the system and is documentation only; the project never executes it. Keep the Arch system fully updated and use a Quickshell package rebuilt against the installed Qt version. A development environment reporting a Qt ABI mismatch needs its Quickshell package rebuilt/updated before native-session acceptance testing. Optional services include NetworkManager, PipeWire/WirePlumber and UPower; the shell degrades gracefully if unavailable. Do not enable/replace services blindly on an existing KDE installation.

## Reversible user-level installation

```sh
./scripts/install-local --dry-run
./scripts/install-local
```

The installer creates:

- `~/.local/share/nothing-shell/app/` — managed application payload;
- `~/.local/bin/nothing-shell` — nested development launcher;
- `~/.local/bin/nothing-session` — explicit standalone session launcher;
- `~/.local/share/wayland-sessions/nothing-shell.desktop` — **staged** session definition;
- `~/.local/share/nothing-shell/installation.json` — hashes for managed files.

It refuses existing conflicting files. It does not modify Plasma, `~/.config/hypr`, `/usr`, services or login-manager defaults. Set `--prefix /absolute/path` to test elsewhere. This initial installer does not do in-place upgrades: uninstall the managed payload first, inspect any preserved edits, then install again. Personal settings remain separate.

## Separate login session

SDDM normally discovers entries under `/usr/share/wayland-sessions`, **not** the staged user directory. The generated `.desktop` file points to the absolute installed `nothing-session` wrapper. Registering it in SDDM requires an administrator-reviewed copy to the system session directory, after explicit approval. The local installer does not perform that step or change the default session. Desktop Studio offers a separate single-file registration action with explicit confirmation and Polkit authorization. Start with nested testing and review the live acceptance checklist before opting into the preview login session.

`nothing-session` refuses to start inside an active Wayland/X11 desktop: use `nothing-shell` there. A standalone login session uses `~/.config/nothing-shell/settings.json` and `~/.local/state/nothing-shell/` for logs. It starts its own private D-Bus session, notification provider and session-local authentication/portal companions. Super+L uses the bundled hyprlock config. Comprehensive idle policy and native acceptance are incomplete, so this remains an experimental preview rather than a verified daily-session release.

## Uninstall and reset

```sh
./scripts/install-local --uninstall
```

Use the same `--prefix` if changed. Uninstall removes only unchanged files recorded in its manifest and reports edited files left behind. It preserves all personal settings and unrelated files. If an administrator separately registered the SDDM entry, they must separately remove that single entry; keep the Plasma entry.

Reset local settings with `scripts/nothingctl config reset` (or the Preferences reset button). It first renames the old settings to `settings.before-reset-<timestamp>.json`, including malformed JSON, then writes defaults. For development settings, set `NOTHING_SHELL_CONFIG_HOME="$PWD/.dev/config"` when using the CLI. Version 1 partial configs receive missing defaults in memory; unsupported versions are preserved and rejected. Future schema versions need explicit migrations before release.

## Recovery

- Nested session: close its host window, use Super+Shift+Escape inside it, or Ctrl+C in its launching terminal. The launcher only terminates its own process group.
- Shell UI crashed but Hyprland still works: use **Super+Ctrl+R** inside that session to request a guarded restart of this project’s shell. This shortcut is wired but still needs live compositor verification. Alternatively, use Super+Enter for Kitty, inspect `.dev/logs/`, and rerun the explicit shell command using `NOTHING_SHELL_ROOT` and the same config. Do not launch duplicate panel/notification daemons.
- Experimental login session: exit with Super+Shift+Escape and select **Plasma (Wayland)** in the login manager. A TTY (`Ctrl+Alt+F3`) remains the recovery path if the compositor is unresponsive.
- No desktop/config reset requires deleting Plasma configuration, changing the default login session or reinstalling KDE.

## Development isolation

Set `NOTHING_SHELL_DEV_HOME=/absolute/test/path` to keep development settings and logs in a different isolated directory. Parent activation/startup tokens are removed from nested launches.

The nested launcher uses an independent `dbus-run-session` so desktop activation cannot reuse a KDE single-instance app in the parent bus. It disables libseat seat acquisition by forcing the seatd backend to a non-socket `/dev/null`, leaving Aquamarine's Wayland backend to connect to the parent display. It sets `HYPRLAND_NO_SD_VARS`, `HYPRLAND_NO_SD_NOTIFY` and `HYPRLAND_NO_SD_TARGET` to prevent importing its display environment into the user's systemd manager. It never starts `plasmashell`.

A nested compositor still needs access to the parent's Wayland socket and GPU render node; environments that deny these cannot run it. Offscreen QML tests deliberately avoid this requirement.


## v0.1 standalone companions

Standalone startup validates the extra dependency set with `scripts/check-deps --session`. It launches a private bus and sets `XDG_CURRENT_DESKTOP=NothingShell:Hyprland`; session-local portal preferences select GTK for general dialogs and the Hyprland backend for screencast/screenshot. Existing user portal preferences keep their normal precedence. No desktop configuration is overwritten. Companions stop when this compositor exits, using its Linux pidfd rather than a global process kill.

The session menu checks logind capabilities and uses ordinary interactive authorization for suspend/reboot/poweroff. Reboot, poweroff and logout require confirmation. Physical power actions are unavailable in nested mode. If service access is unavailable, controls stay disabled or show the service error. Locking is scoped to the current display; a nested lock does not lock the parent KDE session.

Suspend is intentionally disabled in v0.1 until secure lock-before-sleep handoff is verified; the shell does not claim an automatic locking policy. Explicit lock, logout, reboot and poweroff remain capability-guarded.
