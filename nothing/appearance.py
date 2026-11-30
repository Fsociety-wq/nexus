"""Generate bounded compositor settings from validated values, never from prompt text."""
import os, subprocess
from . import config

def lua(data):
    data=config.validate(data)
    enabled='false' if data['performance']=='eco' or data['reducedMotion'] or data['animations']=='off' else 'true'
    speed=4 if data['animations']=='enhanced' else 2.4
    accent=data['accent'][1:]+'ff'
    return (f"hl.config({{animations={{enabled={enabled}}},decoration={{rounding={data['roundness']//2}}},"
            f"general={{col={{active_border='rgba({accent})'}}}}}});"
            f"hl.animation({{leaf='windows',enabled=true,speed={speed},bezier='nothingEase',style='popin 97%'}});"
            f"hl.animation({{leaf='fade',enabled=true,speed={speed*.65},bezier='nothingEase'}});"
            f"hl.animation({{leaf='workspaces',enabled=true,speed={speed},bezier='nothingEase',style='slide'}})")

def sync(data):
    if os.environ.get('NOTHING_SHELL_SESSION_KIND') not in ('nested','standalone') or not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
        return ''
    try:
        result=subprocess.run(['hyprctl','eval',lua(data)],capture_output=True,text=True,timeout=3)
        if result.returncode:return 'Shell style saved; compositor update failed: '+(result.stderr or result.stdout).strip()[:180]
    except (OSError,subprocess.TimeoutExpired) as exc:return 'Shell style saved; compositor update unavailable: '+str(exc)[:180]
    return ''
