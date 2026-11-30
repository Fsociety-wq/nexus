"""One short-lived independent display transaction; timeout restores the snapshot."""
import fcntl,json,os,re,select,signal,subprocess,sys,time,uuid,threading
from pathlib import Path
from . import config,devices


def folder():
    path=config.config_path().parent/'display-preview'
    if path.is_symlink():raise ValueError('Каталог перегляду не може бути посиланням.')
    path.mkdir(parents=True,exist_ok=True,mode=0o700);return path

def record(token):
    if not isinstance(token,str) or not re.fullmatch(r'[a-f0-9]{32}',token):raise ValueError('Некоректний ідентифікатор перегляду.')
    path=folder()/(token+'.json')
    if path.is_symlink() or not path.is_file() or path.stat().st_size>8192:raise ValueError('Перегляд недоступний.')
    data=json.loads(path.read_text())
    if data.get('instance')!=os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):raise ValueError('Перегляд належить іншому сеансу.')
    return path,data

def decide(token,action):
    if not devices.owned():raise RuntimeError('Потрібен сеанс Nothing Shell.')
    path,data=record(token)
    if action not in ('keep','revert') or data['phase']!='pending' or time.time()>=data['expires']:raise ValueError('Перегляд уже завершився.')
    decision=path.with_suffix('.decision')
    if decision.is_symlink():raise ValueError('Некоректний файл підтвердження.')
    config.atomic_write(decision,{'action':action})
    return {'token':token,'phase':'confirming' if action=='keep' else 'reverting'}

def status(token):return record(token)[1]

def begin(root,data):
    if not devices.owned():raise RuntimeError('Потрібен сеанс Nothing Shell.')
    # The worker validates again while holding its transaction lock.
    child=subprocess.Popen([sys.executable,str(root/'scripts/display-preview'),json.dumps(data,separators=(',',':'))],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
    try:
        if not select.select([child.stdout],[],[],10)[0]:raise RuntimeError('Не вдалося запустити захист повернення екрана.')
        line=child.stdout.readline(8192)
        response=json.loads(line)
        if response.get('error'):raise RuntimeError(response['error'])
        return response
    except (ValueError,OSError,RuntimeError):
        child.terminate();raise
    finally:
        child.stdout.close()
        threading.Thread(target=child.wait,daemon=True).start()

def observed(name,mode,scale):
    width,height=map(int,mode.split('@')[0].split('x'))
    refresh=float(mode.split('@')[1].removesuffix('Hz'))
    for pause in (.25,.65):
        time.sleep(pause)
        current=next((m for m in devices.monitor_list() if m['name']==name),None)
        if current and current['width']==width and current['height']==height and abs(current['scale']-scale)<.01 and abs(current['refresh']-refresh)<.2:return True
    return False

def _run(data,duration=15):
    path=folder();lock=path/'active.lock'
    if lock.is_symlink():raise ValueError('Некоректний файл блокування.')
    with lock.open('a') as lease:
        try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Інший перегляд екрана ще триває.')
        monitors=devices.monitor_list();before=devices.display_request(data,monitors)
        token=uuid.uuid4().hex;target=path/(token+'.json');decision=target.with_suffix('.decision')
        state={'token':token,'phase':'starting','instance':os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'),'expires':time.time()+duration,'message':''}
        config.atomic_write(target,state)
        changed=False;kept=False;announced=False
        def interrupted(*_):raise InterruptedError('Перегляд перервано.')
        signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
        try:
            changed=True
            devices.hypr('eval',devices.monitor_lua(before,data['mode'],data['scale']))
            if not observed(before['name'],data['mode'],data['scale']):raise RuntimeError('Hyprland не підтвердив запитаний режим. Повертаємо попередній.')
            state.update(phase='pending',expires=time.time()+duration)
            config.atomic_write(target,state)
            print(json.dumps(state),flush=True);announced=True
            until=time.monotonic()+duration
            while time.monotonic()<until:
                if decision.exists():
                    if decision.is_symlink() or decision.stat().st_size>256:raise ValueError('Некоректне підтвердження.')
                    action=json.loads(decision.read_text()).get('action')
                    if action=='keep':kept=True;break
                    if action=='revert':break
                time.sleep(.15)
        except (OSError,ValueError,RuntimeError,InterruptedError) as exc:state['message']=str(exc)[:300]
        finally:
            signal.signal(signal.SIGTERM,signal.SIG_IGN);signal.signal(signal.SIGINT,signal.SIG_IGN)
            if changed and not kept:
                try:
                    devices.hypr('eval',devices.monitor_lua(before,devices.restore_mode(before),before['scale']))
                    if not observed(before['name'],devices.restore_mode(before),before['scale']):raise RuntimeError('Hyprland не підтвердив попередній режим.')
                    state['phase']='reverted'
                except (OSError,ValueError,RuntimeError) as exc:state.update(phase='failed',message='Не вдалося повернути режим: '+str(exc)[:250])
            elif kept:state['phase']='kept'
            else:state['phase']='failed'
            config.atomic_write(target,state);decision.unlink(missing_ok=True)
        if not announced:print(json.dumps({'error':state['message'] or 'Не вдалося змінити екран.'}),flush=True)
        return state

def run(data,duration=15):
    handlers={sig:signal.getsignal(sig) for sig in (signal.SIGTERM,signal.SIGINT)}
    try:return _run(data,duration)
    finally:
        for sig,handler in handlers.items():signal.signal(sig,handler)
