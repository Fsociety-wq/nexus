#!/usr/bin/env python3
"""Terminal worker for reviewed catalog recipes. Never run the whole app as root."""
import argparse
import fcntl
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from install_core import make_plan, roots, create_backup, restore_backup, write_json, tree_digest

PACKAGE_MAP = {'git':'git', 'bash':'bash', 'script':'util-linux', 'sudo':'sudo',
    'plasma-apply-lookandfeel':'plasma-workspace', 'kreadconfig6':'kconfig',
    'kwriteconfig6':'kconfig', 'kvantummanager':'kvantum', 'stow':'stow', 'Hyprland':'hyprland', 'konsave':None, 'make':'make'}
PACKAGE_MAP.update({'font:'+entry['id']:entry['package'] for entry in json.loads(Path(__file__).with_name('appearance_library.json').read_text())['fonts']})


def catalog_item(project):
    entries = json.loads(Path(__file__).with_name('github_catalog.json').read_text())['entries']
    return next(item for item in entries if item['id'] == project)


def app_paths():
    locations = roots()
    base = locations['data']/'seasonal-overlay'
    return locations, base/'github', base/'installations'


def inspect(project, variant='dark', full_packages=True):
    locations, library, _ = app_paths()
    return make_plan(catalog_item(project), library/project, variant, full_packages, locations)


def validate_job(job_dir):
    locations, _, jobs = app_paths()
    path = Path(job_dir).absolute()
    if path.is_symlink() or path.parent.resolve() != jobs.resolve():
        raise ValueError('Завдання має бути в бібліотеці встановлень програми.')
    plan = json.loads((path/'plan.json').read_text())
    if plan.get('locations') != {key:str(value) for key,value in locations.items()}:
        raise ValueError('Розташування особистих папок змінилось. Підготуй новий план.')
    item = catalog_item(plan['project'])
    if item['repo'] != plan.get('repo'):
        raise ValueError('Джерело конфігу не відповідає каталогу.')
    return path, plan


def terminal_run(command, cwd, log, runner=subprocess.run):
    print('\n▶ '+shlex.join(command), flush=True)
    # util-linux script preserves interactive prompts and sudo's terminal.
    # Only terminal OUTPUT is logged, never keyboard input.
    env = os.environ.copy()
    project = json.loads((cwd.parent/'plan.json').read_text())['project']
    if project == 'blacksuan-dots':
        tools = roots()['data']/'seasonal-overlay/tools/bin'
        env['PATH'] = str(cwd.parent/'tools')+os.pathsep+str(tools)+os.pathsep+env.get('PATH', '')
    return runner(['script', '--quiet', '--flush', '--return', '--log-out', str(log),
                   '--command', shlex.join(command)], cwd=str(cwd), env=env).returncode


def run_job(job_dir, restore=False, runner=terminal_run):
    job_dir, plan = validate_job(job_dir)
    state_path = job_dir/'state.json'
    def state(status, message):
        write_json(state_path, dict(status=status, message=message, project=plan['project'], pid=os.getpid()))
        print(message, flush=True)
    try:
        if restore:
            state('restoring', 'Повертаю збережені особисті файли…')
            recovery = restore_backup(plan, job_dir)
            state('restored', 'Особисті файли повернуто. Поточну версію збережено: '+recovery+
                  '. Для повного оновлення KDE вийди та зайди в сеанс. Пакети й системні служби не відкочуються.')
            return 0
        current = inspect(plan['project'], plan['variant'], plan['full_packages'])
        for key in ['root', 'revision', 'digest', 'commands', 'route', 'backup_paths']:
            if current[key] != plan[key]:
                raise ValueError('Конфіг або план змінився після перевірки. Підготуй план заново.')
        if current['missing']:
            raise ValueError('Бракує інструментів: '+', '.join(current['missing']))
        if (job_dir/'backup.json').exists():
            raise ValueError('Це завдання вже запускалося. Для повторного встановлення підготуй нове завдання.')
        if shutil.disk_usage(job_dir).free < plan['backup_bytes']+current['source_bytes']+100_000_000:
            raise ValueError('Недостатньо місця для копії конфігів та вихідного коду.')
        state('preparing', 'Зберігаю точну копію перевіреного конфігу…')
        frozen = job_dir/'source'
        shutil.copytree(plan['root'], frozen, symlinks=True)
        for link in frozen.rglob('*'):
            if '.git' in link.relative_to(frozen).parts or not link.is_symlink():
                continue
            original = Path(plan['root'])/link.relative_to(frozen)
            target = original.resolve()
            if os.path.isabs(os.readlink(link)):
                relative = target.relative_to(Path(plan['root']).resolve())
                link.unlink()
                link.symlink_to(os.path.relpath(frozen/relative, link.parent))
        if tree_digest(frozen) != plan['digest']:
            raise ValueError('Конфіг змінився під час підготовки. Підготуй нове завдання.')
        if plan['project'] == 'blacksuan-dots':
            # Upstream assumes the checkout lives directly under HOME. Our
            # library is elsewhere, so explicitly target the real user home.
            tools = job_dir/'tools'
            tools.mkdir()
            real_stow = shutil.which('stow')
            shim = tools/'stow'
            shim.write_text('#!'+sys.executable+'\nimport subprocess,sys\nsys.exit(subprocess.call(['+
                repr(real_stow)+', "--target", '+repr(plan['locations']['home'])+']+sys.argv[1:]))\n')
            shim.chmod(0o700)
        state('backing_up', 'Створюю резервну копію перед змінами…')
        create_backup(plan, job_dir)
        state('running', 'Резервна копія готова. Запускаю встановлення…')
        last_output = ''
        for index, command in enumerate(plan['commands']):
            log = job_dir/f'command-{index+1:02d}.log'
            code = runner(command, frozen, log)
            if code:
                state('failed', f'Команда завершилася з кодом {code}. Копія та журнали збережені; можна відновити особисті файли.')
                return code
            if command[0] == 'kreadconfig6':
                last_output = subprocess.run(command, capture_output=True, text=True, timeout=10).stdout.strip()
        if plan.get('icon_theme') and last_output != plan['icon_theme']:
            state('needs_attention', 'KDE не підтвердив вибраний набір іконок. Копію збережено.')
            return 2
        if plan['theme'] and last_output != plan['theme']:
            state('needs_attention', 'Інсталятор завершився, але KDE не підтвердив вибрану глобальну тему. Перевір журнал або скористайся відновленням.')
            return 2
        if plan['route'] == 'arch':
            config = Path(plan['locations']['config'])/'hypr'
            if not ((config/'hyprland.conf').exists() or (config/'hyprland.lua').exists()):
                state('needs_attention', 'Інсталятор завершився, але основний конфіг Hyprland не знайдений. Перевір відповіді та журнал інсталятора.')
                return 2
        state('completed', 'Інсталятор успішно завершився.'+
              (' Тему KDE підтверджено.' if plan['theme'] else ' Перевір інструкції автора щодо повторного входу в сеанс.')+
              (' Щоб відкрити Hyprland, вибери цю сесію на екрані входу; KDE автоматично не закривається.' if plan['route'] == 'arch' else ''))
        return 0
    except KeyboardInterrupt:
        state('interrupted', 'Встановлення перервано. Збережену копію можна відновити; пакети та системні зміни перевір окремо.')
        return 130
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        state('failed', str(exc))
        return 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inspect', action='store_true')
    parser.add_argument('--project')
    parser.add_argument('--variant', choices=['light','dark'], default='dark')
    parser.add_argument('--configs-only', action='store_true')
    parser.add_argument('--job')
    parser.add_argument('--restore', action='store_true')
    parser.add_argument('--dependencies')
    args = parser.parse_args()
    if os.geteuid() == 0:
        print('Запускай студію від свого користувача. Системні паролі вводяться лише у sudo, коли це потрібно інсталятору.')
        return 1
    if args.inspect:
        try:
            print(json.dumps(inspect(args.project, args.variant, not args.configs_only), ensure_ascii=False))
            return 0
        except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    locations, _, jobs = app_paths()
    jobs.mkdir(parents=True, exist_ok=True)
    lock = (jobs/'installer.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('Інше встановлення ще працює. Дочекайся завершення.')
        return 1
    if args.dependencies:
        names = json.loads(args.dependencies)
        if not isinstance(names, list) or not names or any(name not in PACKAGE_MAP for name in names):
            raise ValueError('Неочікуваний список залежностей.')
        packages = sorted({PACKAGE_MAP[name] for name in names if PACKAGE_MAP[name]})
        command = ['sudo', 'pacman', '-S', '--needed', *packages]
        print('Буде встановлено базові залежності: '+', '.join(packages), flush=True)
        print('Пароль, якщо потрібен, запитає sudo у цьому терміналі.', flush=True)
        code = subprocess.run(command).returncode if packages else 0
        if code == 0 and 'konsave' in names:
            tools = locations['data']/'seasonal-overlay/tools'
            print('Встановлюю konsave в окреме середовище програми: '+str(tools), flush=True)
            code = subprocess.run([sys.executable, '-m', 'venv', str(tools)]).returncode
            if code == 0:
                code = subprocess.run([str(tools/'bin/python'), '-m', 'pip', 'install', 'konsave']).returncode
        print('Завершено. Повернись у студію та повтори перевірку плану.', flush=True)
    elif args.job:
        code = run_job(args.job, restore=args.restore)
    else:
        parser.error('Вкажи --inspect, --job або --dependencies')
    fcntl.flock(lock, fcntl.LOCK_UN)
    lock.close()
    if sys.stdin.isatty():
        try:
            input('\nНатисни Enter, щоб закрити це вікно…')
        except (EOFError, KeyboardInterrupt):
            pass
    return code


if __name__ == '__main__':
    sys.exit(main())
