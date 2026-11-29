"""Read-only capability checks. No service changes, network requests or private config dumps."""
from __future__ import annotations
import os
import re
import shutil
import socket
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

@dataclass(frozen=True)
class Check:
    name: str
    status: str
    message: str
    remedy: str = ''

def version_check(name: str,output: str,code: int) -> Check:
    minimum=(0,57,0) if name=='Hyprland' else (0,3,2)
    match=re.search(r'\b'+re.escape(name)+r'\s+(\d+)\.(\d+)(?:\.(\d+))?',output,re.I)
    compatible=bool(match) and tuple(int(value or 0) for value in match.groups())>=minimum
    message=output.splitlines()[0][:180] if output else f'Exit {code}.'
    return Check(name,'ok' if code==0 and compatible else 'blocked',message,'' if code==0 and compatible else 'Required minimum: '+'.'.join(map(str,minimum))+'. Run scripts/check-deps for the package plan.')

def socket_check(name: str, path: Path) -> Check:
    try:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(1);client.connect(str(path))
        return Check(name,'ok','Socket is accessible; service behavior still needs live testing.')
    except OSError as exc:
        return Check(name,'blocked',f'Socket unavailable: {exc.strerror or type(exc).__name__}.','Run from the regular KDE Wayland terminal; check that the required service is running.')

def collect(*, probe_qml: bool=True) -> list[Check]:
    checks=[]
    for name,args in [('Hyprland',['--version']),('quickshell',['--version'])]:
        executable=shutil.which(name)
        if not executable:
            checks.append(Check(name,'blocked','Executable is missing.','Run scripts/check-deps for the package plan.'));continue
        try:
            result=subprocess.run([executable,*args],capture_output=True,text=True,timeout=5)
            checks.append(version_check(name,result.stdout or result.stderr,result.returncode))
        except (OSError,subprocess.TimeoutExpired) as exc:checks.append(Check(name,'blocked',type(exc).__name__,'Check/update this package.'))
    with tempfile.TemporaryDirectory(prefix='nothing-doctor-') as directory:
        root=Path(directory)
        try:
            with socket.socket(socket.AF_UNIX) as server:server.bind(str(root/'probe.sock'))
            checks.append(Check('unix-sockets','ok','Can create a private Unix socket.'))
        except OSError as exc:checks.append(Check('unix-sockets','blocked',f'Cannot create Unix sockets: {exc.strerror}.','Nested Wayland and a private D-Bus session cannot start here. Run outside the execution sandbox.'))
        if probe_qml and shutil.which('quickshell'):
            source=root/'probe.qml'
            source.write_text('import QtQuick\nimport Quickshell\nShellRoot { Timer {interval:100;running:true;onTriggered:{console.log("NOTHING_SHELL_DOCTOR_OK");Qt.quit();}} }\n')
            runtime=root/'runtime';runtime.mkdir(mode=0o700)
            env={**os.environ,'XDG_RUNTIME_DIR':str(runtime),'XDG_CONFIG_HOME':str(root/'config'),'XDG_CACHE_HOME':str(root/'cache'),'XDG_STATE_HOME':str(root/'state'),'QT_QPA_PLATFORM':'offscreen'}
            for key in ('WAYLAND_DISPLAY','DISPLAY','DBUS_SESSION_BUS_ADDRESS','HYPRLAND_INSTANCE_SIGNATURE'):env.pop(key,None)
            try:
                result=subprocess.run(['quickshell','--no-color','-p',str(source)],env=env,capture_output=True,text=True,timeout=8)
                output=result.stdout+result.stderr
                checks.extend(qml_result(output))
            except (OSError,subprocess.TimeoutExpired) as exc:checks.append(Check('qml-runtime','blocked',type(exc).__name__,'Check Quickshell/Qt package compatibility.'))
    display=os.environ.get('WAYLAND_DISPLAY');runtime=Path(os.environ.get('XDG_RUNTIME_DIR','/nonexistent'))
    if display:checks.append(socket_check('parent-wayland',Path(display) if Path(display).is_absolute() else runtime/display))
    else:checks.append(Check('parent-wayland','blocked','No WAYLAND_DISPLAY in this environment.','Nested development must be launched inside a Wayland desktop.'))
    checks.append(socket_check('system-bus',Path('/run/dbus/system_bus_socket')))
    return checks

def qml_result(output: str) -> list[Check]:
    okay='NOTHING_SHELL_DOCTOR_OK' in output
    result=[Check('qml-runtime','ok' if okay else 'blocked','Minimal real Quickshell configuration ran.' if okay else 'Quickshell did not reach the readiness marker.','' if okay else 'Check Quickshell/Qt compatibility and the offscreen Qt platform plugin.')]
    if 'was built against Qt' in output:
        result.append(Check('qt-build','warning','Quickshell reports a different build-time Qt version.','Update/rebuild Quickshell against the installed Qt before live acceptance testing. No packages were changed.'))
    return result

def report(checks: list[Check]) -> dict:
    return {'schema':1,'readyForNestedTest':not any(c.status=='blocked' for c in checks),'checks':[asdict(c) for c in checks]}
