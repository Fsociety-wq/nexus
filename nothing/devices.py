"""Bounded Hyprland requests scoped to this shell; no arbitrary commands or paths."""
import json,os,re,subprocess,math
from . import config

INPUT_DEFAULTS={'keyboardLayout':'us,ua','keyboardSwitch':'alt_shift','pointerSpeed':0,'naturalScroll':True,'tapToClick':True}
LAYOUTS=('us,ua','us','ua','us,gb','us,de','us,pl')
SWITCHES={'alt_shift':'grp:alt_shift_toggle','ctrl_shift':'grp:ctrl_shift_toggle','caps':'grp:caps_toggle'}

def owned():
    return os.environ.get('NOTHING_SHELL_SESSION_KIND') in ('standalone','nested') and bool(os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'))

def hypr(*args):
    if not owned():raise RuntimeError('Дія доступна лише всередині сеансу Nothing Shell.')
    try:r=subprocess.run(['hyprctl',*args],capture_output=True,text=True,timeout=4)
    except (OSError,subprocess.TimeoutExpired) as exc:raise RuntimeError('Hyprland не відповідає.') from exc
    if r.returncode or r.stdout.lstrip().lower().startswith(('error','err:')):raise RuntimeError('Hyprland не прийняв налаштування. '+(r.stderr or r.stdout)[:160])
    return r.stdout

def checked_input(data):
    if not isinstance(data,dict) or set(data)-set(INPUT_DEFAULTS):raise ValueError('Некоректні параметри введення.')
    result={**INPUT_DEFAULTS,**data}
    if not isinstance(result['keyboardLayout'],str) or not isinstance(result['keyboardSwitch'],str) or result['keyboardLayout'] not in LAYOUTS or result['keyboardSwitch'] not in SWITCHES:raise ValueError('Обери підтримувану розкладку та перемикання.')
    if type(result['pointerSpeed']) is not int or not -100<=result['pointerSpeed']<=100:raise ValueError('Швидкість вказівника має бути від -100 до 100.')
    for key in ('naturalScroll','tapToClick'):
        if type(result[key]) is not bool:raise ValueError('Некоректний перемикач тачпада.')
    return result

def input_path():return config.config_path().parent/'input.json'
def input_read():
    path=input_path()
    if not path.exists():return dict(INPUT_DEFAULTS)
    if path.is_symlink() or path.stat().st_size>4096:raise ValueError('Некоректний файл введення; його не змінено.')
    return checked_input(json.loads(path.read_text()))

def input_lua(data):
    d=checked_input(data)
    return "hl.config({input={kb_layout='%s',kb_options='%s',sensitivity=%.2f,touchpad={natural_scroll=%s,tap_to_click=%s}}})"%(d['keyboardLayout'],SWITCHES[d['keyboardSwitch']],d['pointerSpeed']/100,str(d['naturalScroll']).lower(),str(d['tapToClick']).lower())

def input_apply(data):
    data=checked_input(data)
    with config.locked(input_path()):
        before=input_read()
        hypr('eval',input_lua(data))
        try:config.atomic_write(input_path(),data)
        except OSError:
            hypr('eval',input_lua(before));raise
    return data

def monitor_list():
    data=json.loads(hypr('-j','monitors'))
    if not isinstance(data,list) or len(data)>32:raise ValueError('Некоректний список екранів.')
    result=[]
    for item in data:
        if not isinstance(item,dict) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',str(item.get('name',''))):continue
        if not all(type(item.get(k)) in (int,float) and math.isfinite(item[k]) for k in ('width','height','refreshRate','scale','x','y')):continue
        if not 1<=item['width']<=16384 or not 1<=item['height']<=16384 or not 1<=item['refreshRate']<=1000 or not .5<=item['scale']<=4:continue
        source_modes=item.get('availableModes',[])
        if not isinstance(source_modes,list):source_modes=[]
        modes=[m for m in source_modes if isinstance(m,str) and re.fullmatch(r'\d{2,5}x\d{2,5}@\d{1,4}(?:\.\d+)?Hz',m)]
        simple=not item.get('transform',0) and item.get('mirrorOf') in (None,'','none') and str(item.get('currentFormat','')).upper() in ('','XRGB8888','XBGR8888','ARGB8888','ABGR8888') and str(item.get('colorManagementPreset',item.get('cm','srgb'))).lower()=='srgb'
        result.append({'name':item['name'],'label':str(item.get('description') or item['name'])[:200], 'width':int(item['width']),'height':int(item['height']),'refresh':float(item['refreshRate']),'scale':float(item['scale']),'x':int(item['x']),'y':int(item['y']),'modes':modes[:256],'editable':simple})
    if len(result)!=1:
        for item in result:item['editable']=False
    return result

SCALES=(.75,1,1.25,1.5,1.75,2,2.5,3)
def display_request(data,monitors):
    if not isinstance(data,dict) or set(data)!={'name','mode','scale'}:raise ValueError('Некоректний запит екрана.')
    m=next((m for m in monitors if m['name']==data['name']),None)
    if not m or not m['editable']:raise ValueError('Редагування доступне лише для одного звичайного SDR-екрана без повороту чи дзеркала.')
    if data['mode'] not in m['modes'] or type(data['scale']) not in (int,float) or data['scale'] not in SCALES:raise ValueError('Обери доступний режим і масштаб.')
    width,height=map(int,data['mode'].split('@')[0].split('x'))
    if not 64<=width<=16384 or not 64<=height<=16384:raise ValueError('Непідтримуваний розмір екрана.')
    if width/data['scale']<640 or height/data['scale']<400:raise ValueError('За такого масштабу робоча область буде замалою.')
    return m

def monitor_lua(m,mode,scale):
    # m comes only from the bounded monitor parser; mode from its mode list or snapshot.
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',m['name']) or not re.fullmatch(r'\d{2,5}x\d{2,5}@\d{1,4}(?:\.\d+)?(?:Hz)?',mode):raise ValueError('Некоректний режим екрана.')
    if type(scale) not in (int,float) or not math.isfinite(scale) or not .5<=scale<=4:raise ValueError('Некоректний масштаб.')
    return "hl.monitor({output='%s',mode='%s',scale=%s,position='%dx%d'})"%(m['name'],mode.removesuffix('Hz'),scale,m['x'],m['y'])

def restore_mode(m):return '%dx%d@%.3f'%(m['width'],m['height'],m['refresh'])
