# Nothing Shell · v0.1 preview

An original, modular Qt 6 / QML desktop shell built with **Quickshell** on **Hyprland**. Target: Arch Linux and EndeavourOS. This is a desktop shell, not a distribution, ISO or replacement package manager.

**Status: v0.1.0-preview.19, standalone-session implementation with native integration verification pending.** The QML modules, configuration, GIO launching and Hyprland Lua configuration can be exercised independently. A complete live Wayland session must still pass the acceptance checklist below before this is called a verified foundation. Do not use this development build as your only desktop session.

## Start alongside KDE

From the project directory:

```sh
./scripts/check-deps
./scripts/doctor
./scripts/nothing-start --check
./scripts/dev
```

`dev` starts an explicitly configured nested Hyprland under a private development D-Bus session. It uses `.dev/config/settings.json` and `.dev/logs/`. It does not read/write your existing Hyprland configuration, start plasmashell, import activation variables into the KDE session, install packages or change the default login session. The parent desktop remains KDE/KWin; Hyprland is a nested compositor window, not a second compositor for the same physical seat. Nested mode deliberately disables libseat seat acquisition so it cannot take the DRM seat from KDE.

**Exit the nested session:** Super+Shift+Escape while it has focus, close its host window, or Ctrl+C in the terminal that launched it. KDE may intercept some Super shortcuts; click the Nothing Shell launcher button if necessary. Never use a global `pkill Hyprland`/`pkill quickshell` command to clean up.

Minimum implementation target: **Hyprland 0.57+ (Lua API), Quickshell 0.3.2+, Qt 6**, Python 3, GLib/GIO, Kitty. Dolphin is the file manager shortcut. The exact tested dependency versions and limitations are in [docs/VERIFICATION.md](docs/VERIFICATION.md).

## Implemented foundation

- One desktop background layer and one floating panel per connected screen, using Wayland layer-shell; panel exclusivity leaves room for application windows.
- Original monochrome vector background and iconography; dark/light themes and five accents.
- Application discovery from desktop entries, ranked multiword search (case/diacritic insensitive), categories, favorites, recent applications with a clear action, mouse selection and keyboard navigation.
- Desktop entries launched by **GLib/GIO**, including its Exec parsing, field-code processing, working directories and terminal handling. Entry text is never evaluated as a shell command. Launch errors remain visible in the launcher.
- Adaptive panel with a moving numeric workspace strip: the active workspace among 1–10 stays visible, including on compact layouts. Clicking the active workspace (or right-clicking a workspace button) opens the full picker; number keys work inside it. Running-window activation and display hotplug lifecycle handling remain wired to Hyprland.
- Live NetworkManager, PipeWire, UPower and StatusNotifier integrations from Quickshell; missing services show an unavailable state. Volume and mute controls are functional when a sink exists. Tray activation/context menus use StatusNotifier/DBusMenu.
- Standalone private-bus session, managed polkit/portal companions, explicit hyprlock configuration, basic notifications/DND/history and guarded session/power menu. See [v0.1 release notes](docs/RELEASE-0.1.md) for scope and unverified native paths.
- Minute-aligned 12/24-hour clock/date, optional large desktop clock and date, and optional favorite-app shortcuts on wide panels. No per-frame desktop polling; hiding the desktop clock stops its clock timer.
- Preferences for palette, accent, top/bottom panel, height, favorite shortcuts, clock format/visibility, interface motion, reduced motion and recent-app privacy. Atomic, validated, versioned JSON with a lock for concurrent updates. Reset preserves the original file.
- Explicit development launcher, dependency checks, read-only config verification, reversible user installation and a staged Wayland session entry.

System indicators and window-management actions are wired to real services. Their behavior with live D-Bus services, an actual Hyprland compositor, monitor hotplug and hardware still needs integration testing. Offscreen tests do not prove Wayland focus, layer exclusivity, rendering performance or hardware behavior.

## Shortcuts

| Shortcut | Action |
|---|---|
| Super+Space | Toggle application launcher |
| Super+Comma | Toggle foundation preferences |
| Super+Ctrl+R | Request restart of this Nothing Shell shell only |
| Super+Enter | Kitty |
| Super+E | Dolphin |
| Super+L | Lock this session with hyprlock |
| Super+Q | Close focused window |
| Super+V | Toggle floating/tiling for focused window |
| Super+F | Toggle fullscreen |
| Super+1…0 | Workspace 1…10 |
| Super+Shift+1…0 | Move window to workspace |
| Super+arrows | Directional window focus |
| Super+left/right mouse drag | Move/resize a window |
| Alt+Shift | English/Ukrainian keyboard layout |
| Super+Shift+Escape | Exit this Hyprland session |

Inside launcher search: Up/Down select, Page Up/Down jump through results, Enter launches, Escape closes, Ctrl+D toggles the selected favorite, and Ctrl+1/2/3 selects All/Favorites/Recent. Exact/prefix name matches rank above keyword matches; query words can appear in a different order.

These configure Hyprland; Nothing Shell does not replace the compositor's window manager. The default workflow uses dwindle tiling plus individual floating windows. Full Desktop/Developer profiles are Milestone 3 work.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The tests use temporary configuration/data/runtime directories. They cover corruption preservation, defaults/migration, concurrent updates, GIO argument handling, the real QML launcher/preferences/status modules, light/dark palette updates, reduced motion, favorites/recents, installer conflicts, uninstall preservation, QML parsing and Hyprland's configuration validator. Socket capability is reported separately; a skip is not a successful live compositor test.

To render the real components in a test window (no Wayland layer-shell):

```sh
NOTHING_SHELL_ROOT="$PWD" NOTHING_SHELL_CONFIG_HOME="$PWD/.dev/config" \
QT_QUICK_CONTROLS_STYLE=Basic quickshell -p test-shell.qml
```

The harness exits after rendering. `NOTHING_SHELL_CAPTURE=/absolute/path.png` optionally saves a frame. This is a test harness for the same modules, not an alternative implementation or a substitute for the real desktop.

## Installation and recovery

See [docs/INSTALL.md](docs/INSTALL.md). No installation or login-manager modification happens merely by checking out or testing this repository.

## Architecture

| Directory | Responsibility |
|---|---|
| `shell/` | Screen lifecycle, layer-shell surfaces, popup keyboard focus, IPC |
| `components/` | Accessible buttons, surfaces and typography |
| `modules/` | Panel, launcher, desktop, system panel, foundation preferences |
| `services/` | Settings queue, app model, Hyprland and system services |
| `nothing/` | Typed Python configuration, GIO launch and install utilities |
| `themes/` | Shared design tokens and motion preferences |
| `assets/` | Original SVGs; no proprietary Nothing art |
| `hypr/` | Separate Lua compositor configuration |
| `session/` | Wayland session template |
| `scripts/` | Development, diagnostics, installation and CLI |
| `tests/` | Automated tests, native QML harness |
| `docs/` | Setup, verification, design and roadmap |

There is no Python background polling service. The Python launch supervisor waits for the compositor without a polling loop; configuration and app-launch helpers are transient. Qt service bindings are event driven. The clock updates once per minute. Static background motifs repaint on geometry/theme changes; local raster backgrounds load on source/geometry changes with a short optional entrance fade, not continuous repaint polling. The notification expiry timer runs only while expiring notifications or a toast exist; companion lifetime is event-driven through pidfd. Noto Sans and DejaVu Sans Mono are requested from system fonts (with Qt fallback); proprietary Nothing fonts and bundled commercial artwork are not used.

## Next milestones

See [docs/ROADMAP.md](docs/ROADMAP.md). Comprehensive quick settings, widget framework, overview, profiles, automatic idle-lock policy and full settings application are **not implemented**. The v0.1 preview adds basic notifications, explicit locking and source/Arch packaging; their live acceptance remains pending. There are no decorative buttons claiming to provide them.

MIT license for original project code and assets; dependencies retain their own licenses. Nothing Shell is an independent project with no affiliation to Nothing, KDE, Hyprland or the distributions.


## Foundation recovery tools

`./scripts/doctor` checks supported versions, runs a minimal real Quickshell config in a temporary offscreen environment, detects Quickshell/Qt build warnings and checks socket capabilities. `--json` prints a report containing no preferences, recent app history or raw logs. It never installs packages or enables services. Exit 2 means a required capability is blocked; this is not a successful live-session test.

The launcher closes only after confirmed helper success. Settings/history operations share one ordered queue, so a late app-launch response cannot overwrite a newer preference. Failure to save recent history after a successful launch is a warning rather than a false app-launch failure. Settings locks time out instead of waiting forever; malformed helper responses preserve the previous state and release the queue.

Lazy popup panels have an error screen with **Retry panel** and **Close** if their QML module fails to load. This does not protect against syntax errors in startup imports or compositor failures. Super+Ctrl+R invokes `scripts/restart-shell` inside Hyprland; it selects only this project's Quickshell config, waits for its endpoint to disappear and starts with duplicate protection. The command is tested with isolated executable fixtures; its live compositor behavior remains part of the acceptance gate.


## Compact panels and clock preferences

The panel adjusts to its logical Qt width. Compact layouts shorten the clock and reduce labels while retaining launcher, sound/status and preferences access. The workspace strip shows one, three or five numeric workspaces centered around the current one; use the full picker for workspaces outside that strip. It prefers the active workspace reported for the panel’s monitor. This per-monitor service binding still requires live multi-monitor verification.

Favorite app shortcuts use the existing launcher favorites (up to three to six visible on wide panels, depending on width). They use the same GIO launch/error path as the launcher. Extra favorites remain available in the launcher. The tray has a bounded horizontal viewport instead of pushing controls offscreen; it can be dragged sideways, and focusing a tray item brings it into view.

Preferences add **Show favorite app shortcuts**, **Show date**, **12/24-hour clock** and **Show the large desktop clock**. Preferences and the workspace picker are scrollable on short windows, with a persistent themed scrollbar when content overflows. New version-1 fields receive defaults when reading older configurations; existing values are preserved and the file is not rewritten just by reading it.

Offscreen geometry tests cover widths 480–3840 logical pixels with a synthetic dense tray/favorites list and both clock formats. These are layout checks, not measurements of native 4K rendering speed or hardware services.


## Renamed from NEXUS

The public name, source folder, new commands, session entry, IPC target and default installation/configuration paths now use **Nothing Shell** / `nothing-shell`. Use `scripts/nothing-start`, `scripts/nothingctl` and `NOTHING_SHELL_*` environment variables. The old project folder is a compatibility symlink in this workspace; old `nexus-start` / `nexusctl` command wrappers remain available.

If the new default settings file does not exist, the configuration reader can load the previous `~/.config/nexus-shell/settings.json` without changing it. The next explicit save copies the validated settings to `~/.config/nothing-shell/settings.json`; the old file is preserved. An explicit legacy `NEXUS_CONFIG_HOME` is also honored. Development `.dev/` settings stay with the renamed project directory. Previously installed copies are not rewritten automatically; their own installer remains the uninstall path for those old copies.

For the first computer test, stay inside KDE Wayland, run `scripts/doctor`, resolve any missing dependencies or Quickshell/Qt build mismatch, then run `scripts/dev`. This is a nested experimental test, not a default login-session replacement. Leave with Super+Shift+Escape or Ctrl+C in the launching terminal.


## Companion Desktop Studio

The repository distribution can also include `studio/`, the existing Ukrainian desktop-customization app, with Nothing Shell v0.1 bundled under **Інше → Nothing Shell**. Launch it with `./studio/run.sh --studio` after installing its PySide6 dependency. It supports checking, testing, installing and removing the local preview. Its system-session registration action shows the exact single-file change and requests administrator authorization. It does not switch the default login session.

See [v0.1 release notes](docs/RELEASE-0.1.md) before installing an independent session. The bundled archive contains only the standalone shell; the repository's Studio source is separate to avoid recursive release bundles.


Latest preview artifacts are available under [releases/v0.1.0-preview.19](releases/v0.1.0-preview.19/). This is a source preview; Native Wayland acceptance remains pending.


### Visual refinement · preview.2

Original circular monochrome app symbols, a dotted desktop clock and softer surfaces work in light and dark modes. Common application IDs use bundled symbolic artwork; unknown apps and system tray items retain their application-provided icons. Names and accessible labels remain available. No proprietary Nothing OS artwork or fonts are bundled.

Launcher/session cards and notification toasts have short entrance transitions; buttons respond to pressing and launcher selection fades smoothly. Reduced Motion and Off disable these effects; enabling Reduced Motion also settles an active reveal immediately. There are no continuous animation timers, GPU blur passes or new background processes. The clock repaints on minute, geometry and palette changes. This describes resource behavior, not a measured FPS improvement.

Offscreen captures of the real shared QML components: [dark](docs/screenshots/refined-dark.png), [light](docs/screenshots/refined-light.png). They do not demonstrate a live Wayland session.


### Style lab · preview.3

Open **Preferences → Style lab**, or **Super+Shift+Space** inside Nothing Shell. Pick Signal, Paper, Quiet or Orbit, or describe a style in Ukrainian, Russian or English, for example: `темна, блакитний, панель знизу, м’які кути, плавні анімації`. Review the exact field changes and press Apply. Appearance updates are atomic, and Undo preserves unrelated settings. If the same appearance fields were edited later, Undo refuses to overwrite them.

This is an offline phrase grammar, **not an LLM**. It requires no model, network service or persistent inference process. Unknown words may be ignored and the UI always shows the exact proposal before applying. It supports palette, light/dark mode, panel position/density, corners, motion, clock style, icon style and original desktop motifs. It does not install themes, execute commands, download wallpapers or change KDE.

**Style capsules** (`NS1-…`) transfer appearance settings between machines. They do not include app history, favorites, notes, files or programs. Paste a capsule into Style lab and preview it before applying.

Menu entrance/exit animations preserve their position when toggled rapidly. Keyboard focus is released as soon as a menu closes; the surface unloads after the exit transition. Reduced Motion settles either direction immediately. Validated motion, accent and rounding settings also configure this shell's Hyprland instance at startup and request a live update when saved; live compositor acceptance remains pending.

For login fixes and managed updates, see [INSTALL](docs/INSTALL.md). A session selected while switching users can return to an existing KDE session: fully log out of KDE before testing the separate session.

[Style lab offscreen capture](docs/screenshots/style-lab.png) shows the real QML page and pending proposal; it does not establish native-session acceptance.


### Hyprland shortcuts · preview.4

The isolated configuration now follows the common bindings in the installed Hyprland example. User `~/.config/hypr` is still not sourced or changed.

| Keys | Action |
| --- | --- |
| Super+Q / Super+Enter | Kitty |
| Super+C | Close focused window |
| Super+R / Super+Space | Nothing Shell launcher |
| Super+E | Dolphin |
| Super+V / Super+F | Toggle floating / fullscreen |
| Super+P / Super+J | Pseudotiling / change split |
| Super+S / Super+Shift+S | Show special workspace / send window there |
| Super+1…0 / Super+Shift+1…0 | Workspace / move window |
| Super+mouse wheel | Previous/next workspace |
| Super+M | Session menu with confirmation |
| Super+L | Lock, if hyprlock is installed |
| Super+Ctrl+R | Guarded shell restart |

Media/volume/brightness keys call `playerctl`, `wpctl` and `brightnessctl` where installed. Missing optional utilities are not installed automatically. Bind lookup uses the base keyboard layout, so switching between US/UA does not intentionally change the shortcut positions. Physical keyboard behavior and nested host shortcut interception still need live testing. A recording Lua test verifies registered actions and rejects duplicate key combinations; native Hyprland validates the configuration.

The companion Studio now has a separate native Hyprland overlay mode: see [Studio instructions](studio/README.md). The source archive contains only the shell; the Studio source and native bridge source are separate in this repository.


### Diagnostics and key guide · preview.5

**Super+F1**, or Preferences → Сполучення клавіш, opens an in-shell scrollable shortcut guide, including recovery and the direct session-exit binding. The guide is a real QML module using the same lazy page lifecycle as the launcher.

Studio preferences display the active overlay backend independently of the saved next-launch choice. **Перевірити готовність Hyprland** runs an on-demand read-only process with a timeout, bounded visible output and shutdown cleanup. It checks the session, access to the Wayland socket, LayerShellQt and build dependencies. No packages or effects are started. A readable CLI report is also available: `python3 studio/hyprland_check.py` (`--json` for structured output).

Native bridge caches now have a SHA-256 integrity record. A missing or mismatching record causes a rebuild before the library is loaded; cache identity includes the bridge source, Qt runtime version and system LayerShellQt library identity. A corrupted cache therefore no longer requires the user to find and delete the cached file manually. Rebuilding still needs the documented development dependencies.

Physical key delivery, native input pass-through and Wayland frame timing remain pending live acceptance; diagnostic readiness is not a substitute for that test.


### 24 original recipes and game fullscreen · preview.6

Open **Style lab → Готові стилі** (Style lab shortcut: Super+Shift+Space). The gallery has search, light/dark/reduced-motion filters, static previews and keyboard selection. Choosing a recipe opens its proposal; only **Застосувати** changes your settings. Every recipe covers all appearance fields, so changing from Game Focus/Quiet back to Signal restores widgets and motion instead of inheriting the previous recipe's omissions. Favorites, recent apps and Do Not Disturb are untouched. Undo and portable style capsules continue to work.

Bundled recipes: **Signal, Paper, Quiet, Orbit, Carbon, Porcelain, Glacier, Mint Circuit, Sakura, Lavender, Amber, Copper, Midnight, Ink, Rose Quartz, Arctic, Terminal, Blueprint, Mono Light, Mono Dark, Game Focus, Studio Light, Cinema, Nord Mist**. They are original shell appearance recipes, not downloaded third-party dotfiles. This implements the ready-made-config alternative without a model or inference service; the optional text input remains an explicit phrase grammar, not AI.

After choosing a recipe, append words such as `preset:paper, червоний, панель знизу` and preview again. CLI catalog: `scripts/nothingctl design presets`.

**Super+F** or **Super+F11** toggles the focused window into true compositor fullscreen and back. Super+F11 is configured with Hyprland's `dont_inhibit` flag for applications requesting shortcut inhibition, but is not enabled on the lock screen. **Super+Shift+F** toggles maximization while keeping reserved panel space. The application’s own F11/Alt+Enter bindings are left available. This controls the compositor's window mode, not a game's internal resolution/rendering options.

Fullscreen dispatch explicitly sets `mode='fullscreen'` and `layout_aware=false`; newly mapped top layers are configured below existing fullscreen windows. Overlay-layer notifications/menus have their normal higher priority. See the official [fullscreen dispatcher](https://wiki.hypr.land/0.55.0/configuring/basics/dispatchers/) and [bind flags](https://wiki.hypr.land/configuring/core/binds/flags/). Lua actions/options and native config parsing are tested; actual game/input-inhibition behavior needs a live Wayland session.

[Галерея 24 стилів · знімок реальних QML-компонентів](docs/screenshots/preset-gallery.png). Знімок не підтверджує живий сеанс Wayland.


### Personal styles and manual previews · preview.7

In **Style lab → Налаштувати**, choose the theme, motion, background, clock, icon style, panel position, accent and corners with ordinary controls. These controls create a validated proposal, not an immediate settings write. **Застосувати** and guarded Undo keep their existing behavior. Choosing a motion preset also updates the draft's Reduced Motion flag consistently.

**Зберегти** names the current preview (or current appearance when no draft exists) and adds it to **Готові стилі → Мої** without applying it. Up to 32 personal styles are stored in the active profile's `style-library.json`, separately from settings; the built-in 24 recipes remain immutable. Names are bounded Unicode text, never filenames or commands. Recipes contain only the appearance allowlist, not favorites, history or DND. Duplicate names and stale previews are rejected.

The personal tile's delete control asks for confirmation and preserves `style-library-before-delete.json` before removing the entry. Removal never changes the current appearance. A malformed library is preserved and reported; the built-in gallery remains available. Nested testing uses its own config profile, so personal styles in that test are separate from the standalone profile. Appearance capsules remain the portable option between profiles.

A new original fullscreen symbol on panels at least 1180 pixels wide toggles the active window using the existing compositor fullscreen action. It stays disabled without an active compositor window; use Super+F / Super+F11 to leave fullscreen when the panel is hidden. Physical click/dispatch behavior still needs live Wayland acceptance.

[Ручні налаштування · знімок реальних QML-компонентів](docs/screenshots/manual-style.png).


### Local wallpapers · preview.8

Open **Preferences → Шпалери**. **Вибрати й застосувати** opens a file picker for a local static PNG/JPG, validates its encoded format and dimensions, copies it into this Nothing Shell profile, and applies it. The original file and KDE/Plasma appearance remain untouched. One image is used across connected shell displays; per-output images and video wallpapers are not implemented.

Choose Fill, Fit or Stretch and a 0–80% dim level. A translucent clock backing keeps the desktop clock legible. The dim slider previews locally while dragging and saves on release; keyboard steps also save. **Фоновий мотив** restores the original vector background. If the cached file is missing or Qt cannot decode it, the desktop motif remains as fallback and the wallpaper page reports the problem.

Imports are bounded to 25 MiB, 36 megapixels and 16384 pixels per side. A small standard-library validator checks the [PNG chunk structure](https://www.w3.org/TR/png/) and common 8-bit baseline/progressive JPEG headers; Qt performs actual decoding. This is not a separate full image codec or a guarantee against every corrupt pixel stream. Unsupported formats and animated PNG are rejected. No new Python libraries, downloads or privileged commands are used.

Content-addressed private copies live in `<active-config>/wallpapers/`, capped at 12. Reimporting the same image reuses its copy. **Очистити старі копії** asks for confirmation and removes only inactive managed cache files, preserving the active wallpaper, unrelated files and originals. These copies are a cache, not a photo archive. Picture files/paths, fit and dim settings are excluded from portable appearance recipes; applying a built-in or personal style preserves the current image. Nested tests and standalone sessions retain their separate profiles.

Image loading is asynchronous; requested texture size is bounded to 4096 pixels per dimension. Larger PNGs may still require a full temporary CPU decode before scaling. Live Wayland file-picker, hotplug and GPU memory/frame-time acceptance remain pending; no performance benchmark is claimed.

[Шпалери · знімок реальних QML-компонентів з оригінальним фоном Dotline](docs/screenshots/wallpapers.png). Знімок не є перевіркою живого Wayland-сеансу.


### Calendar and local notes · preview.9

Click the panel clock to open **Календар і нотатки**. Calendar supports month navigation, today, selected-day display and arrow-key day/week navigation. Weeks start on Monday and use calendar-date arithmetic rather than adding fixed 24-hour intervals. The month grid is local and does not connect to calendar accounts or advertise events/reminders. Its clock is enabled only while the calendar is visible. Audio/network/battery buttons retain access to system status.

**Нотатки** provides one plain-text note per active profile, with an 8192-editor-character limit. Reading happens only when opening the notes tab, then cached draft state survives tab/menu unloads for the lifetime of this shell process. **Зберегти / Ctrl+S** explicitly saves; there is no autosave or filesystem polling. Save before quitting, restarting or recovering the shell: unsaved drafts do not survive process exit.

Notes are separate private files (`notes.json`, mode 0600), not appearance config or portable styles. Saved content is local plaintext, without network synchronization. Revision hashes prevent overwriting externally changed files. **Перечитати** requires confirmation before discarding an unsaved draft. **Попередня версія** restores the prior saved note when no draft is dirty; `notes.before-restore.json` preserves the replaced content. The previous save is retained in `notes.previous.json`.

Unknown schemas, oversized/corrupt files and symlinks are rejected without replacing the original. For manual recovery, preserve the damaged file and inspect the profile's previous-version copies; do not delete the rest of the profile. Nested development and standalone notes remain separate. CLI access (`scripts/nothingctl notes get`) prints note text only when explicitly requested; health/release/style exports do not include it.

Tests exercise leap years, month edges and DST arithmetic, real QML keyboard date selection, lazy note loading, Ctrl+S/button saves, draft persistence across unload/reopen, discard cancellation/confirmation, prior-version restore, stale revisions, bounds and write failures. Native panel click/focus behavior still needs live Wayland acceptance.

Знімки реальних QML-компонентів із тестовим профілем: [календар](docs/screenshots/calendar.png), [нотатки з демонстраційним текстом](docs/screenshots/notes.png).


### Inspired workflows, original window picker · preview.10

Two inspected dotfile projects informed this iteration:

- [JaKooLit Hyprland-Dots keybinds](https://github.com/JaKooLit/Hyprland-Dots/blob/main/config/hypr/configs/Keybinds.conf) expose a searchable keybind menu and a window switcher. Nothing Shell now adds text/chord search to its own **Super+F1** guide.
- [ML4W default bindings](https://github.com/mylinuxforwork/dotfiles/blob/main/dotfiles/.config/hypr/conf/keybindings/default.lua) include repeating keyboard window sizing. Our independent table-driven bindings use **Super+Shift+arrows** for a relative step of 40 and **Super+Ctrl+Shift+arrows** for a fine step of 10. Existing focus and workspace bindings remain unchanged.

These are independently implemented workflows using the existing APIs, not imported dotfiles, scripts, artwork or installers. No third-party setup command is executed and user `~/.config/hypr` is not sourced or modified.

**Super+Tab**, or Preferences → Пошук відкритих вікон, opens our native QML picker. Type title/application words, use the current-workspace checkbox, or enter **`@3 firefox`** to scope to workspace 3. An explicit `@1`–`@999` overrides the checkbox. Arrows choose and Enter activates; Escape closes. App-native Alt+Tab/F11 behavior is not rebound by this feature.

The picker uses event-driven Quickshell toplevel objects and native Wayland activation. It keeps the selected object when the list updates, excludes handles that are not ready, checks that the window still exists, and releases the popup keyboard surface before requesting activation. Titles/search text stay in memory while the module is open and are not added to settings, notes, history, diagnostics or releases. There is no polling process or screenshot capture of window contents.

Search/selection behavior is tested with native-shaped mock controllers; the actual compositor focus request and physical resizing remain pending live acceptance. The implementation contract uses [Quickshell HyprlandToplevel](https://quickshell.org/docs/v0.3.1/types/Quickshell.Hyprland/HyprlandToplevel/), rather than a shell command built from titles.

[Window picker offscreen capture](docs/screenshots/window-search.png) uses demonstration window metadata from the test harness; production uses the live compositor model.

### Dot-matrix icon pack · preview.11

Original static circle artwork for 23 symbols, with dark and light variants.
Style → manual controls → Іконки → Крапкові previews the pack before Apply.
The Signal recipe includes dotted icons; existing saved icon preferences are preserved.
The offline style prompt also understands “крапкові іконки” and “dotted icons”.
Recognized applications and shell buttons use the selected pack; unknown applications retain their own icons.
No animation timer, network request or background polling is added. Native Wayland visual acceptance remains pending.

### Focus ring and customization tiles · preview.12

Click the panel clock → **Фокус** for a session-local countdown with 5/15/25/50-minute presets, pause/resume, reset, a 48-dot ring and a completion indicator in the panel. Enable its desktop widget in the same page. Closing the page does not stop the countdown; restarting the shell resets it. Sleep is accounted for using a wall-clock deadline; system-clock changes can affect the countdown. Completion is visual, without sound or automatic DND changes.

Clock → **Плитки** exposes theme, dot-icon and clock toggles, accent swatches, DND, animation presets and favorites with app icons. Favorites use the existing safe GIO launcher. Window tiles control floating/tiling, split direction, pseudo-tiling, maximize and true fullscreen through a fixed dispatcher allowlist; unavailable outside Hyprland. They operate on the active application, without modifying other Hyprland configurations.

Eco mode immediately disables shell motion and caps wallpaper decoding at 2048 px per dimension, versus 4096 in normal mode. It preserves the selected animation preset for switching back. The next Nothing Shell compositor session also disables its shadows and animations; no CPU governor, monitor refresh rate, system service or application settings are changed. This reduces enabled effects but is not a measured FPS/RAM improvement claim. Reduced-motion preferences take priority. Popup transitions explicitly set their animation endpoints to handle rapid direction changes reliably.

Inspired by Nothing's widget and quick-settings approach ([official Nothing OS overview](https://intl.nothing.tech/nothing-os)); implementation and artwork are original. There is no phone hardware Glyph integration or generative AI in this feature. Offscreen preview: [focus ring](docs/screenshots/focus-preview12.png). Actual Wayland focus, tiling and compositor performance still require native acceptance.

### Audio light and integrated Studio · preview.13

Clock → **Світло** enables our original desktop light visualizer, inspired by [Nothing's Glyph Interface](https://support.nothing.tech/hc/en-us/articles/7456213120273-What-is-the-Glyph-Interface). Choose arcs, bars or dot matrix, monochrome/accent color, size and opacity. The effect is on the desktop background; it does not cover applications or control physical phone LEDs.

Install optional `cava` on Arch (`sudo pacman -S --needed cava`) for audio reaction. CAVA is configured with explicit PipeWire input and `source=auto`, the output monitor described in its [official configuration](https://github.com/karlstav/cava/blob/master/example_files/config). It analyzes the default system output, including application sounds, without a microphone fallback. Eight frequency bands arrive at up to 20 fps, with smoothing and repaint only when values change. No audio files or network requests are made. Only a private temporary CAVA configuration is written, removed when the helper exits. Missing dependencies, unavailable streams and stalled data have visible errors and a manual retry; there is no automatic crash loop. Disable the effect to terminate capture. Eco/reduced-motion/off modes also stop the capture process. It is disabled by default and is intentionally excluded from appearance capsules and presets.

**Nothing Studio · Кастомізація** now ships inside the shell payload. Find it in Applications, Settings, quick tiles or the light panel. It opens as a normal separate Qt application using its existing single-instance mechanism, with the native Hyprland effect backend requested explicitly. Its existing wallpapers, GIFs, seasonal effects and theme tools are included. Optional dependencies are `python-pyside6`; native overlay layers additionally require `layer-shell-qt`, Qt development tools, C++ and pkgconf as reported by the Studio checker. Nothing auto-launches at login. Studio settings remain separate from shell settings and KDE files are not overwritten.

The shell archive excludes `studio/assets/nothing-shell` to avoid recursive self-bundling. Studio's shell-install page explains the managed integration instead of trying to install another nested copy. User-local installation and rollback now include the Studio source/resources. Its startup log is `studio.log` beside the shell settings, with rotation before launches over 1 MiB. Studio launch uses a fixed Python argv, never a shell string.

Verified: real CAVA FFT on synthetic PCM without an audio device; real QML data/lifecycle using a controlled CAVA fixture; process cleanup, validation and migration; offscreen Studio startup. Actual PipeWire routing, desktop layering and GPU cost still require live Wayland acceptance. The [offscreen light preview](docs/screenshots/glyph-preview13.png) uses synthetic test levels.

### Music, compact widgets and responsive tools · preview.14

Clock → **Музика** opens the new MPRIS player panel. It discovers players through Quickshell's native [MPRIS service](https://quickshell.org/docs/v0.3.1/types/Quickshell.Services.Mpris/MprisPlayer/), supports automatic selection of a playing player or manual selection, and checks capabilities before playback, previous/next, shuffle, player-volume or seeking actions. The panel music button appears on wide panels when a player is available. No playerctl subprocess, remote artwork, metadata history or network requests are added.

A compact player can be enabled on the desktop from the music page; it is off by default. Our original dot-record graphic rotates only while playing, visible, and motion is allowed. Position is sampled once per second only on visible playing cards with supported position reporting. Inactive or paused cards have no position timer. Appearance presets preserve the opt-in widget setting. The media watcher is event-driven on D-Bus.

Seek uses five-second keyboard steps and rejects stale drag operations if the selected player or track changes. Unsupported controls are disabled, disconnected players fall back safely, unknown track durations show an em dash, and metadata is rendered as plain text. Player volume is distinct from system output volume. The panel is scrollable on small windows. Focus tools now scroll as well; light capture is disabled when all screens disappear.

Verified with actual Qt/QML rendering and a controlled MPRIS-shaped controller fixture, including buttons, keyboard seeking, stale track handling, disconnects, volume limits and hidden-card timers. Live external-player D-Bus control still needs acceptance outside the socket-restricted sandbox. In a nested session with a private D-Bus, host KDE players may not be visible; start the test player within the nested session. [Offscreen music preview](docs/screenshots/music-preview14.png) uses synthetic metadata.

### Usability reset · preview.15

Settings now opens a small, Ukrainian-language home with five clear destinations: Appearance, Wallpapers, Widgets/effects, Sound/network status and Keyboard help. Detailed controls and Studio remain under Advanced preferences. There is no reset button or style-description prompt on the home page. Nested settings routes now have an explicit Back button; Escape goes back from pages that do not consume it themselves.

The main Appearance route presents six curated choices, an actual miniature of the selected style, a separate Apply button and an undo button after an apply in the current shell process. Selecting a style never applies it. All 24 recipes and saved styles remain available through the gallery; the phrase-based editor is optional under Details. Wallpaper and extra-widget opt-ins are preserved. Undo retains the existing backend protection against overwriting later changes. Fine controls are not removed or reset. Common launcher categories, session actions and device status are now translated to Ukrainian.

This is an interface simplification, **not a daily-driver readiness claim**. Wi-Fi/Bluetooth setup, display/input configuration, verified lock-before-sleep and complete native-session acceptance still need work. The current system panel reports network status; it does not configure Wi-Fi. Keep KDE available.

Verified: guided preview/apply/undo through real QML controls, settings navigation, Back signal, absence of reset on home, short-window scrolling, plus existing launcher/panel/session regression checks. [Settings](docs/screenshots/settings-preview15.png) · [Appearance](docs/screenshots/appearance-preview15.png) are offscreen captures, not live Wayland acceptance.

### Everyday connections · preview.16

Settings → **Звук і підключення** now groups Sound, Wi-Fi and Bluetooth. The panel network button opens Wi-Fi directly. Wi-Fi uses Quickshell's native [Networking API](https://quickshell.org/docs/v0.3.2/types/Quickshell.Networking/Networking/) and NetworkManager on the system bus; no nmcli commands, shell strings, sudo, systemctl or daemon configuration are used. The UI can enable/disable Wi-Fi, find visible networks, connect open/OWE or saved profiles, enter WPA/WPA2/WPA3-Personal credentials and disconnect. Hardware blocks, missing services, unsupported profile types, failed authentication, disappearing adapters and timeouts have explicit states.

Passwords are passed directly to `connectWithPsk()` and cleared from the input on submit/cancel/page destruction. The shell does not persist them, send them through argv or log them; NetworkManager may save credentials in its profile, as its API documents. Ordinary WPA-PSK validates 8–63 ASCII characters or 64 hexadecimal digits. SAE accepts nonempty passwords up to this UI's 1024-character bound. Corporate/hidden networks and VPN need a profile editor; an installed `nm-connection-editor` is opened through the safe GIO application launcher. No profiles are automatically deleted.

Wi-Fi scanning is enabled while the Wi-Fi view is visible and its adapter is enabled; its previous scanner state is restored on unload. Search and a 60-row display cap keep crowded lists manageable. A request is serialized per panel; the 30-second UI timeout does not forcibly cancel NetworkManager's own work. Closing the page does not undo an already requested connection.

Bluetooth uses Quickshell's native [BlueZ adapter/device APIs](https://quickshell.org/docs/v0.3.2/types/Quickshell.Bluetooth/BluetoothDevice/). Enable/disable an adapter, choose among multiple adapters and connect/disconnect **already paired** devices, with battery information where reported. No discovery, automatic trust, forgetting or new pairing is performed. New pairing/PIN flows remain incomplete in the shell; an installed Blueman manager can be opened explicitly. Requests wait for real state changes, with a 15-second error timeout.

Optional Arch packages: `networkmanager`, `bluez`, `nm-connection-editor`, `blueman`. Their system services and authorization policy must already be configured by the user/distribution. This release never installs packages, enables services or changes current network state by itself. Nested sessions share the host system bus; manual radio/connection actions affect the real computer.

Verified: native-shaped fake adapters/networks exercised through actual QML controls, password masking/clearing, open/known/PSK paths, NoSecrets retry, scanner visibility, hardware blocks, pending-operation guards, timeout and disconnected-adapter handling. **Real NetworkManager/BlueZ operations remain unverified in the socket-restricted environment.** Sleep locking, full pairing and complete native-session acceptance remain release blockers; daily-driver readiness is not claimed.

### Screen checks and input settings · preview.17

Settings → **Екран і введення** adds two straightforward tabs. Input settings include a bounded set of keyboard-layout pairs, Alt+Shift/Ctrl+Shift/Caps Lock switching, pointer sensitivity, touchpad natural scrolling and tap-to-click. Changes apply explicitly through validated Hyprland Lua and persist in `input.json` beside shell settings. The isolated session launcher exports only allowlisted values, with independently validated Lua-side defaults. Super+Space remains reserved for the launcher. KDE and `~/.config/hypr` are not modified.

The screen page lists active monitor details and offers advertised resolution/refresh modes plus scale for **one ordinary unrotated, unmirrored 8-bit SDR output**. Multiple outputs, HDR/wide-gamut, 10-bit and rotated/mirrored configurations are read-only. No custom modes, output disabling, position editing or automatic saved-mode restoration is provided. Screen changes are session-only.

A separate, short-lived Python worker takes a mode/scale/position snapshot before the request, checks the observed compositor state, and gives 15 seconds to Keep or Revert. A private per-profile lock permits one pending transaction. Confirmation is tied to its random token and original compositor instance. If the UI/helper exits or the deadline passes, the worker attempts to restore the snapshot independently. It also attempts rollback on apply errors. If the compositor/socket is broken or the worker is forcibly killed, restoration cannot be guaranteed; the UI reports failed recovery when possible. The worker ends after the transaction and does not become a background daemon.

Uses the official [Hyprland monitor API](https://wiki.hypr.land/0.57.0/configuring/core/monitors/) and `hyprctl -j monitors` data. Only validated names, advertised modes and bounded numeric values enter Lua. Commands are fixed argv, never prompt text or shell strings. Requests are refused outside a marked Nothing Shell session.

Verified: Lua accepted by installed Hyprland's config verifier; input persistence/failure rollback; mode allowlists and unsupported-monitor guards; actual helper/worker processes using a controlled compositor fixture; timeout and failed-apply rollback; worker recovery after its parent exits; QML input apply and Keep flow. **No real display or input device was changed during these checks.** Native hardware validation remains pending. Recovery and limits: [screen/input notes](docs/SCREEN-INPUT.md).

### Secret NO · preview.18

**Super+Ctrl+N** opens a short-lived Max Stirner easter egg on the focused screen: our original stylized vector portrait and a large **NO**, covering roughly half the screen width. Escape, a click or the 4.2-second timer dismisses it. The chord is not repeating or enabled on locked screens, and pressing it again toggles the existing popup rather than stacking surfaces. There is no sound, strobing, network request or saved setting. Standard shell reveal transitions respect reduced motion and eco mode.

The portrait is a vector reinterpretation inspired by the public-domain [1892 Engels sketch](https://commons.wikimedia.org/wiki/File:Max_stirner.jpg); [asset attribution](assets/easter-eggs/ATTRIBUTION.md) is shipped with the app. This is a playful stylization rather than a photograph. A fresh Nothing Shell compositor session is needed for the new binding/environment command.

Verified: portrait loading, exact NO label, Escape/click/auto dismissal under reduced motion in actual QML; fixed scoped IPC command and native configuration parsing. Live Wayland key routing still needs native acceptance. [Offscreen preview](docs/screenshots/stirner-preview18.png).

### Sound devices and microphone controls · preview.19

Settings → **Звук і підключення → Звук** now offers output/input device selection, separate output and microphone level/mute, and an expandable application-playback mixer. It uses Quickshell's native [PipeWire API](https://quickshell.org/docs/v0.3.2/types/Quickshell.Services.Pipewire/Pipewire/) with no command subprocesses or audio sampling. Device labels are plain text; source metadata and volume changes are not written into shell history/config. Existing network/battery summaries remain below the controls.

Selection requests set `preferredDefaultAudioSink`/`preferredDefaultAudioSource` and wait for actual default-node changes before reporting success. WirePlumber/session policy may reject or override a preference; an unconfirmed request has a six-second timeout. Existing applications may keep their own routes. Preferences and persistence are managed by the audio server/session manager, not by saving transient node IDs in the shell.

Mute acts only on the selected node; microphone mute is a software control, not a hardware privacy switch. Other inputs and application-specific capture routes are separate. This page does not record, listen to, meter or upload microphone audio. Adjusting volume or selecting a device never automatically unmutes it. Volume writes are limited to 0–100%; existing higher backend volumes are shown but not automatically changed.

The mixer includes playback streams only, with a 40-row cap. Hardware/control metadata is tracked while the sound page is visible; playback-stream metadata is tracked only when its mixer is expanded. Missing servers, transient null defaults, unready/removed nodes, failed selection and stale slider drags are handled without targeting a replacement device. No timers run except during an outstanding route request.

Verified through real QML controls with native-shaped PipeWire fixtures: dropdown delegates, output/source preference confirmation, mute, microphone mute, keyboard volume, limits, separate playback/capture streams, stale targets, timeout and server/device disconnects. **Live PipeWire routing remains unverified in this sandbox.** Nested sessions share the host audio server, so manual controls there affect the real computer. This release does not claim full daily-driver readiness.
