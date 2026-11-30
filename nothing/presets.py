"""Original complete appearance recipes; no downloads or executable configuration."""
from copy import deepcopy
from . import config

STYLE_KEYS = ('theme','accent','panelPosition','panelHeight','animations','reducedMotion',
              'showPinnedApps','showDesktopClock','showPanelDate','clockFormat',
              'desktopMotif','clockStyle','iconStyle','roundness')

# Each recipe covers every style field, so switching away from Quiet/Game Focus
# restores normal widgets and motion instead of inheriting the previous recipe.
_SPECS = [
    ('signal','Signal','Графіт, червоний сигнал і крапковий годинник.',['сигнал'],dict(accent='#ef655b',desktopMotif='orbit',iconStyle='dots')),
    ('paper','Paper','Світла сітка, чіткі кути й звичайний годинник.',['папір','бумага'],dict(theme='light',accent='#5b638f',desktopMotif='grid',clockStyle='plain',roundness=18)),
    ('quiet','Quiet','Чистий стіл, мінімум деталей і жодної анімації.',['тиша','тихий','minimal','мінімалізм','минимализм'],dict(accent='#b9c1ca',desktopMotif='quiet',clockStyle='plain',showPinnedApps=False,showPanelDate=False,roundness=28,animations='off',reducedMotion=True)),
    ('orbit','Orbit','Холодний акцент, великі заокруглення й виразні переходи.',['орбіта','орбита'],dict(accent='#91caff',roundness=32,animations='enhanced')),
    ('carbon','Carbon','Монохромний компактний робочий стіл.',['карбон'],dict(accent='#e2e2de',desktopMotif='quiet',clockStyle='plain',roundness=14,panelHeight=48)),
    ('porcelain','Porcelain','Тепла світла палітра й нижня панель.',['порцеляна'],dict(theme='light',accent='#7f665c',clockStyle='plain',roundness=30,panelPosition='bottom')),
    ('glacier','Glacier','Крижана сітка з крапковими цифрами.',['льодовик'],dict(accent='#91caff',desktopMotif='grid',roundness=24)),
    ('mint-circuit','Mint Circuit','М’ятний технічний стиль із компактною нижньою панеллю.',['м’ятна схема'],dict(accent='#9cdeb9',desktopMotif='grid',panelPosition='bottom',panelHeight=48,roundness=20)),
    ('sakura','Sakura','Світла рожева орбіта й просторі елементи.',['сакура'],dict(theme='light',accent='#bd648c',panelHeight=72,roundness=32)),
    ('lavender','Lavender','Лавандовий акцент і спокійна типографіка.',['лаванда'],dict(accent='#c7b5f4',clockStyle='plain',roundness=30,panelPosition='bottom')),
    ('amber','Amber','Бурштинова сітка для вечірньої роботи.',['бурштин'],dict(accent='#f2c879',desktopMotif='grid',clockStyle='plain',roundness=22)),
    ('copper','Copper','Мідні деталі, орбіта та зібрана панель.',['мідь'],dict(accent='#d99773',roundness=20,panelHeight=54)),
    ('midnight','Midnight','Тихе нічне тло з приглушеним синім.',['опівніч'],dict(accent='#7f9bcf',desktopMotif='quiet',clockStyle='plain',roundness=18,showPanelDate=False)),
    ('ink','Ink','Світла технічна сітка з чорнильним акцентом.',['чорнило'],dict(theme='light',accent='#28292d',desktopMotif='grid',clockStyle='plain',roundness=16,panelHeight=54)),
    ('rose-quartz','Rose Quartz','Рожевий кварц, чисте тло й м’які кути.',['рожевий кварц'],dict(theme='light',accent='#a8567b',desktopMotif='quiet',roundness=32,panelPosition='bottom')),
    ('arctic','Arctic','Світлий холодний стиль із нижньою панеллю.',['арктика'],dict(theme='light',accent='#356b8b',desktopMotif='grid',roundness=20,panelPosition='bottom')),
    ('terminal','Terminal','Зелений акцент, іконки програм і стримана геометрія.',['термінал'],dict(accent='#a9dfa4',desktopMotif='grid',clockStyle='plain',roundness=12,panelHeight=48,iconStyle='original')),
    ('blueprint','Blueprint','Креслярська сітка й пряміші лінії.',['креслення'],dict(accent='#7bb8ef',desktopMotif='grid',clockStyle='plain',roundness=12,panelPosition='bottom',panelHeight=54)),
    ('mono-light','Mono Light','Світлий монохром без декоративного тла.',['світлий монохром'],dict(theme='light',accent='#3b3d42',desktopMotif='quiet',roundness=24,panelPosition='bottom')),
    ('mono-dark','Mono Dark','Темний монохром із крапковим годинником.',['темний монохром'],dict(accent='#e0dfda',desktopMotif='quiet',roundness=24,panelPosition='bottom')),
    ('game-focus','Game Focus','Менше деталей і руху перед запуском гри.',['ігровий фокус'],dict(accent='#ef655b',desktopMotif='quiet',clockStyle='plain',roundness=12,panelHeight=48,animations='off',reducedMotion=True,showDesktopClock=False,showPinnedApps=False,showPanelDate=False)),
    ('studio-light','Studio Light','Простора світла панель та іконки самих програм.',['світла студія'],dict(theme='light',accent='#7b68b8',clockStyle='plain',roundness=32,panelHeight=72,panelPosition='bottom',iconStyle='original')),
    ('cinema','Cinema','Мінімум віджетів, ліловий акцент і нижня панель.',['кінотеатр'],dict(accent='#9f95bd',desktopMotif='quiet',clockStyle='plain',roundness=32,panelPosition='bottom',panelHeight=48,showDesktopClock=False,showPinnedApps=False,showPanelDate=False)),
    ('nord-mist','Nord Mist','Прохолодна сіро-блакитна сітка.',['північний туман'],dict(accent='#9ab7be',desktopMotif='grid',roundness=20)),
]
_BASE = {key:deepcopy(config.DEFAULTS[key]) for key in STYLE_KEYS}
PRESETS = {key:{**deepcopy(_BASE),**changes} for key,_,_,_,changes in _SPECS}


def catalog():
    return [{'id':key,'name':name,'description':description,'aliases':deepcopy(aliases),
             'settings':deepcopy(PRESETS[key])} for key,name,description,aliases,_ in _SPECS]


def phrase_rules():
    import re
    return [(r'(?<!\w)(?:'+ '|'.join(re.escape(value.casefold()) for value in [name,key,*aliases])+r')(?!\w)',PRESETS[key])
            for key,name,_,aliases,_ in _SPECS]
