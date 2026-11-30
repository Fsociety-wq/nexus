#!/usr/bin/env python3
"""On-demand read-only overlay diagnostics. No package, compositor or config changes."""
import argparse,ctypes.util,json,os,shutil,socket,subprocess
from pathlib import Path
from PySide6.QtCore import qVersion
from overlay_backend import is_hyprland


def collect(environment=None):
    env=os.environ if environment is None else environment
    checks=[]
    def add(name,status,message):checks.append({'name':name,'status':status,'message':message})
    add('Сеанс', 'ok' if is_hyprland(env) else 'blocked', 'Виявлено Hyprland.' if is_hyprland(env) else 'Запусти цю перевірку всередині Hyprland; у KDE можна користуватися режимом сумісності.')
    display=env.get('WAYLAND_DISPLAY');runtime=Path(env.get('XDG_RUNTIME_DIR','/nonexistent'))
    if display:
        try:
            path=Path(display) if Path(display).is_absolute() else runtime/display
            with socket.socket(socket.AF_UNIX) as client:client.settimeout(1);client.connect(str(path))
            add('Wayland','ok','Сокет доступний; це ще не перевірка layer-shell і пропускання кліків.')
        except OSError:add('Wayland','blocked','Немає доступу до сокета Wayland. Запускай від звичайного користувача всередині сеансу, без sudo або sandbox.')
    else:add('Wayland','blocked','WAYLAND_DISPLAY відсутній. Нативний оверлей потребує запущеного Wayland-сеансу.')
    add('Qt','ok','PySide6 використовує Qt '+qVersion()+'.')
    library=ctypes.util.find_library('LayerShellQtInterface')
    add('LayerShellQt','ok' if library else 'blocked','Бібліотеку знайдено.' if library else 'Потрібен пакет layer-shell-qt.')
    for name,package in [('c++','base-devel'),('pkg-config','pkgconf')]:
        add(name,'ok' if shutil.which(name) else 'warning','Доступно для першої збірки.' if shutil.which(name) else 'Для першої збірки потрібен '+package+'. Готова коректна копія з кешу може працювати без компілятора.')
    pkg=shutil.which('pkg-config')
    if pkg:
        try:
            result=subprocess.run([pkg,'--modversion','Qt6Gui'],capture_output=True,text=True,timeout=4)
            version=result.stdout.strip()
            compatible=result.returncode==0 and version.split('.')[:2]==qVersion().split('.')[:2]
            add('Заголовки Qt','ok' if compatible else 'warning','Системна версія '+version+'.' if compatible else 'Для збірки потрібні qt6-base та PySide6 із сумісною основною/мінорною версією Qt.')
        except (OSError,subprocess.TimeoutExpired):add('Заголовки Qt','warning','pkg-config не відповів; збірка може бути недоступна.')
    add('Живий тест','warning','Розміщення ефектів і пропускання кліків перевіряються лише під час запуску оверлею. Перевірка нічого не встановлює та не запускає ефектів.')
    return {'schema':1,'readyToTry':not any(row['status']=='blocked' for row in checks),'checks':checks}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--json',action='store_true');args=parser.parse_args()
    result=collect()
    if args.json:print(json.dumps(result,ensure_ascii=False))
    else:
        for row in result['checks']:print(row['status'].upper()+' · '+row['name']+' — '+row['message'])
    return 0 if result['readyToTry'] else 2

if __name__=='__main__':raise SystemExit(main())
