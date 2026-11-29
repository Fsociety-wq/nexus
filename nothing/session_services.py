"""Session-local companion processes; no systemctl or changes to the parent desktop."""
from __future__ import annotations
import os,shutil,subprocess,time
from pathlib import Path

CANDIDATES={
    'authentication-agent':('/usr/lib/polkit-kde-authentication-agent-1','/usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1'),
    'portal-hyprland':('/usr/lib/xdg-desktop-portal-hyprland',),
    'portal-gtk':('/usr/lib/xdg-desktop-portal-gtk',),
    'portal':('/usr/lib/xdg-desktop-portal',),
}

def service_plan() -> list[dict]:
    return [{'name':name,'command':[next((p for p in choices if Path(p).is_file() and os.access(p,os.X_OK)),choices[0])],
             'available':any(Path(p).is_file() and os.access(p,os.X_OK) for p in choices)} for name,choices in CANDIDATES.items()]

def owner(name: str) -> bool:
    tool=shutil.which('gdbus')
    if not tool:raise RuntimeError('gdbus is required for session integration.')
    try:p=subprocess.run([tool,'call','--session','--dest','org.freedesktop.DBus','--object-path','/org/freedesktop/DBus','--method','org.freedesktop.DBus.NameHasOwner',name],capture_output=True,text=True,timeout=4)
    except subprocess.TimeoutExpired as exc:raise RuntimeError('Private session bus did not respond.') from exc
    if p.returncode:raise RuntimeError('Cannot reach the private session bus: '+p.stderr.strip()[:180])
    return 'true' in p.stdout.lower()


def start_services(log,environment:dict[str,str],processes=None) -> list[subprocess.Popen]:
    if environment.get('NOTHING_SHELL_PRIVATE_BUS')!='1':raise RuntimeError('Companions require a Nothing Shell private session bus.')
    processes=[] if processes is None else processes
    for service in service_plan():
        if not service['available']:
            print('Unavailable: '+service['name'],file=log,flush=True);continue
        bus={'portal':'org.freedesktop.portal.Desktop','portal-gtk':'org.freedesktop.impl.portal.desktop.gtk','portal-hyprland':'org.freedesktop.impl.portal.desktop.hyprland'}.get(service['name'])
        if bus and owner(bus):continue
        # A private bus belongs to this launch. Never replace an existing bus owner.
        child=subprocess.Popen(service['command'],env=environment,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        processes.append(child)
        if bus:
            deadline=time.monotonic()+2
            while child.poll() is None and time.monotonic()<deadline:
                if owner(bus):break
                time.sleep(.1)
    return processes
