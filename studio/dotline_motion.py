"""Reversible presets for the bundled original KWin effect."""
MOTION_ID='seasonal-dotline-motion'
MOTION_EFFECTS=(MOTION_ID,'scale','fade','glide','sheet')
MOTION_KEYS=[('kwinrc','Plugins',name+'Enabled') for name in MOTION_EFFECTS]+[
    ('kwinrc','Effect-'+MOTION_ID,key) for key in ('Duration','Distance','Scale')]
MOTION_PRESETS={
    'soft':('М’який',240,16,0.97),
    'quick':('Швидкий',140,8,0.985),
    'quiet':('Мінімум руху',100,0,1.0),
}


def apply_motion(backend,preset,callback):
    if preset not in MOTION_PRESETS:
        callback(False,'Невідомий варіант анімації.');return
    if not backend.begin(callback):return
    backend.preflight()
    try:backend.capture('dotline_motion')
    except (OSError,ValueError) as exc:callback(False,str(exc));return
    _,duration,distance,scale=MOTION_PRESETS[preset]
    for name in MOTION_EFFECTS:
        backend.write(('kwinrc','Plugins',name+'Enabled'),'true' if name==MOTION_ID else 'false')
    for key,value in [('Duration',duration),('Distance',distance),('Scale',scale)]:
        backend.write(('kwinrc','Effect-'+MOTION_ID,key),value)
    for name in MOTION_EFFECTS:backend.effect_state(name,False)
    backend.commands.push([backend.qdbus,'org.kde.KWin','/KWin','org.kde.KWin.reconfigure'])
    backend.commands.push(backend.dbus('loadEffect',MOTION_ID),require_true=True)
    backend.commands.start(lambda ok,msg:callback(ok,'Dotline Motion застосовано.' if ok else msg+' Попередні анімації можна повернути кнопкою нижче.'))
