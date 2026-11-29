"""Reviewed installation recipes and file-level restore points. No GUI or root session."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

KDE_THEMES = {'catppuccin-kde', 'whitesur-kde', 'orchis-kde', 'layan-kde', 'fluent-kde', 'colloid-kde', 'mactahoe-theme', 'lavanda-kde'}
ICON_PACKS = {'papirus-icons', 'tela-icons', 'tela-circle-icons', 'colloid-icons', 'fluent-icons', 'whitesur-icons'}
KDE_FULL = {'blacksuan-dots', 'tahoe-kde'}
ARCH_FULL = {'hyde', 'end4', 'kool-dots'}
CONFIG_NAMES = ['kdeglobals', 'kwinrc', 'kwinrulesrc', 'plasmarc', 'plasmashellrc',
    'plasma-org.kde.plasma.desktop-appletsrc', 'kcminputrc', 'ksplashrc', 'kscreenlockerrc',
    'kglobalshortcutsrc', 'breezerc', 'klassyrc', 'konsolerc', 'Kvantum', 'latte',
    'gtk-3.0', 'gtk-4.0', 'hypr', 'waybar', 'rofi', 'quickshell', 'kitty', 'alacritty',
    'konsole', 'btop', 'cava', 'fish', 'starship.toml', 'wallust', 'swaync', 'wlogout',
    'fastfetch', 'wezterm', 'ghostty', 'ml4w', 'caelestia', 'konsave', 'nvim', 'mpv',
    'zsh', 'fontconfig', 'dolphinrc', 'albertrc', 'darklyrc', 'klassy', 'xsettingsd',
    'autostart', 'systemd/user', 'environment.d', 'fusuma', 'tmux', 'kconf_updaterc',
    'kded5rc', 'ksmserverrc', 'krunnerrc', 'klipperrc', 'plasmanotifyrc', 'spectaclerc',
    'systemsettingsrc', 'xdg-desktop-portal-kderc', 'plasma-localerc', 'gtkrc', 'gtkrc-2.0']
DATA_NAMES = ['aurorae', 'color-schemes', 'plasma/desktoptheme', 'plasma/look-and-feel',
              'plasma/plasmoids', 'plasma/wallpapers', 'wallpapers', 'icons', 'kwin']


def roots(home=None, config=None, data=None):
    home = Path(home or Path.home()).absolute()
    return dict(home=home, config=Path(config or os.environ.get('XDG_CONFIG_HOME', home/'.config')).absolute(),
                data=Path(data or os.environ.get('XDG_DATA_HOME', home/'.local/share')).absolute())


def tracked_paths(route, locations):
    r = locations
    if route == 'icon-pack':
        return list(dict.fromkeys([r['config']/'kdeglobals', r['home']/'.config/kdeglobals', r['data']/'icons', r['home']/'.local/share/icons']))
    names = CONFIG_NAMES if route != 'kde-theme' else CONFIG_NAMES[:15]
    paths = [r['config']/name for name in names] + [r['data']/name for name in DATA_NAMES]
    # Some upstream installers use traditional paths instead of XDG variables.
    paths += [r['home']/'.config'/name for name in names]
    paths += [r['home']/'.local/share'/name for name in DATA_NAMES]
    if route != 'kde-theme':
        paths += [r['home']/name for name in ['.bashrc', '.zshrc', '.zprofile', '.profile',
            '.gtkrc-2.0', '.Xresources', '.zsh', '.tmux.conf', '.gitconfig', '.zshenv', '.p10k.zsh', '.local/bin', '.local/share/fonts', '.local/share/konsave']]
    # Drop overlapping children: snapshots must never restore a child twice.
    result = []
    for path in sorted(set(paths), key=lambda p: (len(p.parts), str(p))):
        if not any(path.is_relative_to(parent) for parent in result):
            result.append(path)
    return result


def available_route(item):
    if item['id'] in ICON_PACKS:
        return 'icon-pack'
    if item['id'] in KDE_THEMES:
        return 'kde-theme'
    if item['id'] in KDE_FULL:
        return 'kde-profile'
    if item['id'] in ARCH_FULL:
        return 'arch'
    return None


def is_arch():
    values = {}
    for line in Path('/etc/os-release').read_text().splitlines():
        if '=' in line:
            key, value = line.split('=', 1)
            values[key] = value.strip('"')
    return values.get('ID') in ('arch', 'cachyos') or 'arch' in values.get('ID_LIKE', '').split()


def git_value(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise ValueError('Не вдалося перевірити Git-репозиторій: '+result.stderr.strip()[:180])
    return result.stdout.strip()


def verify_repo(root, item):
    if not root.is_dir() or root.is_symlink() or not (root/'.git').is_dir() or (root/'.git').is_symlink():
        raise ValueError('Спочатку завантаж конфіг у бібліотеку.')
    origin = git_value(root, 'remote', 'get-url', 'origin').rstrip('/').removesuffix('.git')
    expected = 'https://github.com/'+item['repo']
    if origin.casefold() != expected.casefold():
        raise ValueError('Адреса Git-репозиторію відрізняється від джерела в каталозі.')
    return git_value(root, 'rev-parse', 'HEAD')


def tree_digest(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if '.git' in relative.parts:
            continue
        if path.is_symlink():
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('У репозиторії є посилання за межі його папки: '+str(relative))
            value = ('link:'+str(path.resolve().relative_to(root.resolve()))).encode()
        elif path.is_file():
            value = path.read_bytes()
        else:
            continue
        digest.update(str(relative).encode()+b'\0'+hashlib.sha256(value).digest())
    return digest.hexdigest()


def recipe(item, root, variant='dark', full_packages=True):
    project = item['id']
    light = variant == 'light'
    commands, theme = [], ''
    route = available_route(item)
    if project == 'catppuccin-kde':
        flavor = 'Latte' if light else 'Mocha'
        commands = [['bash', 'install.sh', '-q', '-n', '4' if light else '1', '13', '2', 'auto']]
        theme = f'Catppuccin-{flavor}-Blue'
    elif project in {'whitesur-kde', 'orchis-kde', 'layan-kde'}:
        name = {'whitesur-kde':'WhiteSur', 'orchis-kde':'Orchis', 'layan-kde':'Layan'}[project]
        commands = [['bash', 'install.sh']]
        theme = f'com.github.vinceliuice.{name}'+('' if light else '-dark')
        if project == 'whitesur-kde':
            commands[0] += ['-c', 'light' if light else 'dark']
    elif project in {'fluent-kde', 'colloid-kde', 'mactahoe-theme', 'lavanda-kde'}:
        name = {'fluent-kde':'Fluent','colloid-kde':'Colloid','mactahoe-theme':'MacTahoe','lavanda-kde':'Lavanda'}[project]
        suffix = ('-light' if light else '-dark') if project in {'fluent-kde','colloid-kde'} else ('-Light' if light else '-Dark')
        theme = 'com.github.vinceliuice.'+name+suffix
        metadata = root/'plasma/look-and-feel'/theme/'metadata.json'
        if not metadata.is_file():
            raise ValueError('Не знайдено очікуваного пакета Plasma 6: '+theme)
        commands = [['bash','install.sh']]
        if project == 'fluent-kde': commands[0] += ['-c', 'light' if light else 'dark']
        commands.append(['kvantummanager','--set',name])
    elif project in ICON_PACKS:
        commands = ([['make','install','PREFIX='+str(Path.home()/'.local')]] if project == 'papirus-icons' else [['bash','install.sh']])
        if project == 'papirus-icons' and not (root/'Makefile').is_file():
            raise ValueError('Не знайдено Makefile набору Papirus.')
        icon_theme = item['icon_light' if light else 'icon_dark']
        commands += [['kwriteconfig6','--file','kdeglobals','--group','Icons','--key','Theme',icon_theme],
            [sys.executable,str(Path(__file__).with_name('kde_notify.py')),'--icons'],
            ['kreadconfig6','--file','kdeglobals','--group','Icons','--key','Theme']]
    elif project == 'blacksuan-dots':
        commands = [['git', '-c', 'core.hooksPath=/dev/null', 'submodule', 'update', '--init', '--recursive'], ['bash', 'install.sh']]
    elif project == 'tahoe-kde':
        commands = [[sys.executable, 'installer/install.py', '--theme', variant]]
    elif project == 'hyde':
        commands = [['git', '-c', 'core.hooksPath=/dev/null', 'submodule', 'update', '--init', '--recursive'], ['bash', 'Scripts/install.sh', '--no-nvidia']]
        if not full_packages:
            commands[-1].append('--restore')
    elif project == 'end4':
        commands = [['git', '-c', 'core.hooksPath=/dev/null', 'submodule', 'update', '--init', '--recursive'], ['bash', 'setup', 'install' if full_packages else 'install-files']]
    elif project == 'kool-dots':
        # The project's copy tool handles its own prompts. Package installation
        # is a separate upstream distro chooser, not an invented package list.
        commands = ([['bash', 'Distro-Hyprland.sh']] if full_packages else []) + [['bash', 'copy.sh']]
    else:
        raise ValueError('Цей проєкт доступний для перегляду, але перевіреного автоматичного адаптера поки немає.')
    if theme and project != 'catppuccin-kde':
        if project in {'whitesur-kde', 'orchis-kde', 'layan-kde'}:
            commands.append(['kvantummanager', '--set', {'whitesur-kde':'WhiteSur', 'orchis-kde':'Orchis', 'layan-kde':'Layan'}[project]])
        commands.append(['plasma-apply-lookandfeel', '-a', theme])
    scripts = []
    if project == 'papirus-icons':
        if not (root/'Makefile').resolve().is_relative_to(root.resolve()):
            raise ValueError('Makefile має бути всередині репозиторію.')
        scripts.append('Makefile')
    for cmd in commands:
        if cmd[0] in ('bash', sys.executable) and len(cmd) > 1:
            if cmd[0] == sys.executable and cmd[1] == str(Path(__file__).with_name('kde_notify.py')):
                continue
            path = root/cmd[1]
            if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('Очікуваний інсталятор не знайдено: '+cmd[1]+'. Можливо, структура проєкту змінилася.')
            scripts.append(cmd[1])
    if theme:
        commands.append(['kreadconfig6', '--file', 'kdeglobals', '--group', 'KDE', '--key', 'LookAndFeelPackage'])
    return route, commands, scripts, theme


def footprint(paths):
    total = 0
    for root in paths:
        if root.is_symlink():
            continue
        if root.is_file():
            total += root.stat().st_size
        elif root.is_dir():
            for base, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = [name for name in dirs if not (Path(base)/name).is_symlink()]
                for name in files:
                    path = Path(base)/name
                    if not path.is_symlink():
                        total += path.stat().st_size
    return total


def alias_target(path, locations):
    if not path.is_symlink() or not path.exists():
        return None
    target = path.resolve()
    if not any(target.is_relative_to(Path(base).resolve()) for base in locations.values()) or path.absolute().is_relative_to(target):
        raise ValueError('Не можна автоматично зберегти зовнішнє або циклічне посилання: '+str(path))
    return target


def make_plan(item, root, variant='dark', full_packages=True, locations=None):
    root = Path(root).absolute()
    locations = locations or roots()
    revision = verify_repo(root, item)
    route, commands, scripts, theme = recipe(item, root, variant, full_packages)
    if route == 'arch' and not is_arch():
        raise ValueError('Цей майстер повних збірок призначений для Arch Linux та похідних.')
    required = {'git', 'bash', 'script'} | {cmd[0] for cmd in commands}
    if route == 'arch':
        required |= {'pacman', 'sudo'}
        if not full_packages:
            required.add('Hyprland')
    if route == 'kde-profile' and item['id'] == 'blacksuan-dots':
        required |= {'stow', 'konsave'}
    if route.startswith('kde'):
        required |= {'plasma-apply-lookandfeel', 'kwriteconfig6', 'kreadconfig6'}
    tool_path = os.environ.get('PATH', '')
    if item['id'] == 'blacksuan-dots':
        tool_path = str(locations['data']/'seasonal-overlay/tools/bin')+os.pathsep+tool_path
    missing = sorted(name for name in required if not shutil.which(name, path=tool_path))
    paths = tracked_paths(route, locations)
    aliases = [alias_target(path, locations) for path in paths]
    size = footprint(paths+[path for path in aliases if path is not None])
    return dict(version=1, project=item['id'], name=item['name'], repo=item['repo'], route=route,
        root=str(root), revision=revision, digest=tree_digest(root), variant=variant,
        full_packages=bool(full_packages), commands=commands, scripts=scripts, theme=theme, icon_theme=(item['icon_light' if variant == 'light' else 'icon_dark'] if route == 'icon-pack' else ''),
        missing=missing, locations={key:str(value) for key,value in locations.items()},
        backup_paths=[str(path) for path in paths], backup_bytes=size, source_bytes=footprint([root]),
        created=datetime.now(timezone.utc).isoformat())


def write_json(path, data):
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    temporary.replace(path)


def remove_path(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def copy_path(source, dest):
    if source.is_symlink():
        dest.symlink_to(os.readlink(source), target_is_directory=source.is_dir())
    elif source.is_dir():
        shutil.copytree(source, dest, symlinks=True)
    else:
        shutil.copy2(source, dest)


def create_backup(plan, job_dir):
    job_dir = Path(job_dir)
    locations = {key:Path(value) for key,value in plan['locations'].items()}
    expected = tracked_paths(plan['route'], locations)
    if [str(path) for path in expected] != plan['backup_paths']:
        raise ValueError('План резервної копії некоректний.')
    if shutil.disk_usage(job_dir).free < plan['backup_bytes'] + 100_000_000:
        raise ValueError('Недостатньо вільного місця для резервної копії.')
    backup = job_dir/'backup'
    backup.mkdir(mode=0o700)
    entries = []
    for index, path in enumerate(expected):
        slot = str(index)
        exists = path.exists() or path.is_symlink()
        if exists:
            copy_path(path, backup/slot)
        target = alias_target(path, locations)
        row = dict(path=str(path), slot=slot, existed=exists)
        if target is not None:
            copy_path(target, backup/(slot+'-target'))
            row['target'] = str(target)
        entries.append(row)
    write_json(job_dir/'backup.json', dict(version=1, complete=True, entries=entries))
    return entries


def restore_backup(plan, job_dir):
    job_dir = Path(job_dir)
    record = json.loads((job_dir/'backup.json').read_text())
    locations = {key:Path(value) for key,value in plan['locations'].items()}
    expected = tracked_paths(plan['route'], locations)
    entries = record.get('entries', [])
    if (record.get('version') != 1 or not record.get('complete') or len(entries) != len(expected)
        or any(row.get('path') != str(path) or row.get('slot') != str(index)
               for index, (row, path) in enumerate(zip(entries, expected)))):
        raise ValueError('Резервна копія не відповідає цьому завданню.')
    # Validate every source before replacing the first destination.
    for row in entries:
        source = job_dir/'backup'/row['slot']
        if row['existed'] and not (source.exists() or source.is_symlink()):
            raise ValueError('У копії відсутній файл: '+row['path'])
        if row.get('target'):
            if not source.is_symlink():
                raise ValueError('Некоректна копія символічного посилання.')
            link = Path(row['path']).parent/os.readlink(source)
            target = Path(row['target'])
            if target != link.resolve() or not any(target.is_relative_to(Path(base).resolve()) for base in locations.values()):
                raise ValueError('Ціль символічного посилання змінилася: '+row['path'])
            saved_target = job_dir/'backup'/(row['slot']+'-target')
            if not saved_target.exists():
                raise ValueError('У копії немає вмісту символічного посилання.')
    recovery = job_dir/('before-restore-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])
    recovery.mkdir(mode=0o700)
    for row in entries:
        if row.get('target'):
            target = Path(row['target'])
            if target.exists() or target.is_symlink():
                shutil.move(str(target), str(recovery/(row['slot']+'-target')))
            target.parent.mkdir(parents=True, exist_ok=True)
            copy_path(job_dir/'backup'/(row['slot']+'-target'), target)
    for row, path in zip(entries, expected):
        # Preserve the current version as well, so restoring is itself reviewable.
        if path.exists() or path.is_symlink():
            shutil.move(str(path), str(recovery/row['slot']))
        if row['existed']:
            path.parent.mkdir(parents=True, exist_ok=True)
            copy_path(job_dir/'backup'/row['slot'], path)
    return str(recovery)
