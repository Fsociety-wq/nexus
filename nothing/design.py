"""Small offline style grammar: proposals only, never code, commands or downloads."""
from __future__ import annotations
import base64, hashlib, json, re
from pathlib import Path
from . import config

KEYS = ('theme','accent','panelPosition','panelHeight','animations','reducedMotion',
        'showPinnedApps','showDesktopClock','showPanelDate','clockFormat',
        'desktopMotif','clockStyle','iconStyle','roundness')
PRESETS = {
    'signal': dict(theme='dark',accent='#ef655b',desktopMotif='orbit',clockStyle='dots',iconStyle='symbolic',roundness=26,animations='balanced',reducedMotion=False),
    'paper': dict(theme='light',accent='#5b638f',desktopMotif='grid',clockStyle='plain',iconStyle='symbolic',roundness=18,animations='balanced',reducedMotion=False),
    'quiet': dict(theme='dark',accent='#b9c1ca',desktopMotif='quiet',clockStyle='plain',showPinnedApps=False,showPanelDate=False,roundness=28,animations='off',reducedMotion=True),
    'orbit': dict(theme='dark',accent='#91caff',desktopMotif='orbit',clockStyle='dots',iconStyle='symbolic',roundness=32,animations='enhanced',reducedMotion=False),
}

def signature(data):
    return hashlib.sha256(json.dumps({k:data[k] for k in KEYS},sort_keys=True).encode()).hexdigest()

def checked(changes):
    if not isinstance(changes,dict) or not changes or set(changes)-set(KEYS):
        raise ValueError('Style changes may contain appearance settings only.')
    config.validate({**config.DEFAULTS,**changes})
    return changes

def export(path=None):
    data=config.read(path)
    raw=json.dumps({k:data[k] for k in KEYS},separators=(',',':')).encode()
    return 'NS1-'+base64.urlsafe_b64encode(raw).decode().rstrip('=')

def plan(prompt: str,path=None):
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>4096:
        raise ValueError('Describe a style or paste a style capsule (up to 4096 characters).')
    text=prompt.strip();changes={};notes=[]
    if text.startswith('NS1-'):
        try:
            raw=base64.b64decode(text[4:]+'='*((-len(text[4:]))%4),altchars=b'-_',validate=True)
            changes=checked(json.loads(raw))
        except (ValueError,UnicodeError) as exc:raise ValueError('Invalid style capsule. Nothing has been changed.') from exc
        notes.append('Portable style capsule; no files, apps or commands are included.')
    else:
        if len(text)>800:raise ValueError('Please use a description of up to 800 characters.')
        text=text.casefold()
        # Words/phrases are matched explicitly. Unknown intent is never guessed by executing anything.
        rules=[
            (r'\b(signal|сигнал)\b',PRESETS['signal']),
            (r'\b(paper|папір|бумага)\b',PRESETS['paper']),
            (r'\b(orbit|орбіта|орбита)\b',PRESETS['orbit']),
            (r'\b(quiet|minimal|мінімалізм|минимализм|тиша|тихий)\b',PRESETS['quiet']),
            (r'\b(dark|темн\w*|тёмн\w*)\b',{'theme':'dark'}),
            (r'\b(light|світл\w*|светл\w*)\b',{'theme':'light'}),
            (r'\b(red|червон\w*|красн\w*)\b',{'accent':'#ef655b'}),
            (r'\b(blue|блакит\w*|синій|синім|синим|синий)\b',{'accent':'#91caff'}),
            (r'\b(green|м.ят\w*|зелен\w*)\b',{'accent':'#9cdeb9'}),
            (r'\b(purple|лаванд\w*|фіолет\w*|фиолет\w*)\b',{'accent':'#c7b5f4'}),
            (r'\b(bottom|знизу|внизу)\b',{'panelPosition':'bottom'}),
            (r'\b(top|зверху|вверху)\b',{'panelPosition':'top'}),
            (r'\b(compact|компакт\w*)\b',{'panelHeight':48}),
            (r'\b(spacious|простор\w*)\b',{'panelHeight':72}),
            (r'\b(rounded|м.як\w*|округл\w*)\b',{'roundness':32}),
            (r'\b(grid|сітка|сетк\w*)\b',{'desktopMotif':'grid'}),
            (r'\b(plain clock|звичайний годинник|обычные часы)\b',{'clockStyle':'plain'}),
            (r'\b(dotted clock|крапковий годинник|точечные часы)\b',{'clockStyle':'dots'}),
            (r'\b(original icons|оригінальні іконки|оригинальные иконки)\b',{'iconStyle':'original'}),
            (r'\b(monochrome|монохром\w*|білі іконки|белые иконки)\b',{'iconStyle':'symbolic'}),
            (r'\b(enhanced|виразні анімації|выразительные анимации)\b',{'animations':'enhanced','reducedMotion':False}),
            (r'\b(balanced|плавні анімації|плавные анимации)\b',{'animations':'balanced','reducedMotion':False}),
            (r'\b(no animation\w*|без анімаці\w*|без анимаци\w*|less motion|менше руху)\b',{'animations':'off','reducedMotion':True}),
        ]
        matches=[]
        for order,(pattern,values) in enumerate(rules):
            for match in re.finditer(pattern,text):matches.append((match.start(),order,values))
        for _,_,values in sorted(matches):changes.update(values)
        colours=re.findall(r'#[0-9a-f]{6}\b',text)
        if colours:changes['accent']=colours[-1]
        if not changes:raise ValueError('Не розпізнано стиль. Спробуй: «темна, червоний, панель знизу, плавні анімації» або Signal / Paper / Quiet / Orbit.')
        notes.append('Offline phrase matching, not a neural model. Unrecognized words are ignored; review the exact changes below.')
    checked(changes)
    before=config.read(path)
    return {'base':signature(before),'changes':changes,'diff':[
        {'key':key,'before':before[key],'after':value} for key,value in changes.items() if before[key]!=value], 'notes':notes}

def apply(proposal,path=None):
    path=path or config.config_path()
    if not isinstance(proposal,dict) or set(proposal)-{'base','changes','diff','notes'}:
        raise ValueError('Invalid style proposal.')
    changes=checked(proposal.get('changes'))
    with config.locked(path):
        before=config.read(path)
        if proposal.get('base')!=signature(before):raise ValueError('Appearance changed after preview. Preview again before applying.')
        after=config.validate({**before,**changes})
        touched={k:v for k,v in changes.items() if before[k]!=v}
        if touched:
            config.atomic_write(path.parent/'design-undo.json',{'before':{k:before[k] for k in touched},'after':touched})
            config.atomic_write(path,after)
    return after

def undo(path=None):
    path=path or config.config_path();backup=path.parent/'design-undo.json'
    with config.locked(path):
        if not backup.exists():raise ValueError('No design change to undo.')
        if backup.stat().st_size>8192:raise ValueError('Invalid design undo record.')
        record=json.loads(backup.read_text());old=checked(record['before']);new=checked(record['after'])
        if set(old)!=set(new):raise ValueError('Invalid design undo record.')
        current=config.read(path)
        if any(current[k]!=v for k,v in new.items()):raise ValueError('These appearance settings changed since applying. Undo would overwrite them; no changes made.')
        result=config.validate({**current,**old});config.atomic_write(path,result);backup.unlink()
    return result
