"""Small, reversible KDE accent presets; no background worker or downloads."""
from PySide6.QtGui import QColor

ACCENTS={
    'signal':('Сигнал','#ff796f'),
    'ice':('Лід','#91caff'),
    'mint':('М’ята','#9cdeb9'),
    'lavender':('Лаванда','#c7b5f4'),
    'peach':('Персик','#ffc39d'),
    'mono':('Монохром','#efefef'),
}
GROUPS=('Window','View','Button','Selection','Tooltip','Complementary','Header')
ACCENT_KEYS=[('kdeglobals','General','AccentColor')]+[
    ('kdeglobals','Colors:'+group,key) for group in GROUPS
    for key in ('ForegroundActive','ForegroundLink','DecorationFocus')]+[
    ('kdeglobals','Colors:Selection',key) for key in
    ('BackgroundNormal','BackgroundAlternate','ForegroundNormal','ForegroundInactive')]


def accent_changes(preset):
    if preset not in ACCENTS:raise ValueError('Невідомий акцент.')
    color=QColor(ACCENTS[preset][1]);rgb=f'{color.red()},{color.green()},{color.blue()}'
    changes={key:rgb for key in ACCENT_KEYS}
    for key in ('ForegroundNormal','ForegroundInactive','ForegroundActive'):
        changes[('kdeglobals','Colors:Selection',key)]='22,22,22'
    return changes
