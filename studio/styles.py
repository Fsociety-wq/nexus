"""Curated appearance profiles, validation and user-saved combinations."""
import copy
import json
import math
from PySide6.QtGui import QColor
from particle_effects import EXTRA_LABELS
from holiday_catalog import LABELS as HOLIDAY_LABELS

MODES = set(EXTRA_LABELS) | set(HOLIDAY_LABELS) | {'auto', 'winter', 'spring', 'summer', 'autumn', 'hearts', 'halloween', 'festive'}
SCENES = {'aurora', 'stars', 'rain', 'sunset', 'sakura', 'ocean', 'matrix', 'gif', 'video', 'image', 'daycycle', 'playlist'}


def style(mode, scene, tint, density, speed, clock_style):
    return dict(mode=mode, density=density, speed=speed, effect_opacity=.85,
                effects_enabled=True, tint=tint,
                widget=dict(enabled=True, style=clock_style, x=3, y=10, scale=1., opacity=.9, seconds=False),
                wallpaper=dict(scene=scene, source='', speed=.7))


BUILTINS = {
    'Dotline': style('summer', 'stars', '#efeee9', .25, .3, 'dotline'),
    'Сакура': style('spring', 'sakura', '#ffc1dc', .85, .65, 'minimal'),
    'Космічна ніч': style('summer', 'stars', '#b5dfff', .65, .7, 'neon'),
    'Осінній затишок': style('autumn', 'sunset', '', .7, .6, 'glass'),
    'Зимова казка': style('winter', 'aurora', '#edf8ff', 1.2, .7, 'glass'),
    'Кіберпанк': style('matrix', 'matrix', '#6effb8', .45, .7, 'neon'),
    'Океан': style('bubbles', 'ocean', '#b4f4ff', .55, .65, 'minimal'),
    'Зорепад': style('meteors', 'stars', '#c3e7ff', .3, .6, 'neon'),
    'Лавандовий вечір': style('spring', 'sakura', '#c7b6ee', .4, .4, 'minimal'),
    'М’ятний спокій': style('summer', 'aurora', '#addecf', .3, .4, 'glass'),
    'Тихий космос': style('summer', 'stars', '#c9d2ed', .2, .3, 'minimal'),
    'Святковий настрій': style('confetti', 'sunset', '', 1., .8, 'glass'),
}
DESCRIPTIONS = {
    'Dotline': 'Власна тема KDE, натхненна Nothing OS: монохром, червоний акцент і крапковий годинник.',
    'Лавандовий вечір': 'Лавандові пелюстки, ніжний рожевий фон і повільний рух.',
    'М’ятний спокій': 'М’ятні світлячки, спокійне сяйво та скляний годинник.',
    'Тихий космос': 'Мінімум світлячків, зоряний фон і стриманий годинник.',
    'Сакура': 'Рожеве небо, легкі пелюстки та мінімалістичний годинник.',
    'Космічна ніч': 'Метеори, блакитні світлячки та неоновий годинник.',
    'Осінній затишок': 'Теплий захід сонця, повільне листя й темне скло.',
    'Зимова казка': 'Північне сяйво, м’який сніг та прохолодна палітра.',
    'Кіберпанк': 'Зелений цифровий дощ, темне небо й неоновий годинник.',
    'Океан': 'Бірюзові хвилі, повільні бульбашки та мінімалістичний годинник.',
    'Зорепад': 'Метеори на зоряному фоні й м’які блакитні акценти.',
    'Святковий настрій': 'Кольорове конфеті на тлі теплого заходу сонця.',
}


def number(value, low, high):
    if isinstance(value, bool):
        raise ValueError('Некоректне числове налаштування стилю.')
    result = float(value)
    if not math.isfinite(result):
        raise ValueError('Некоректне числове налаштування стилю.')
    return max(low, min(high, result))


def validate(data):
    if not isinstance(data, dict) or data.get('mode') not in MODES:
        raise ValueError('Некоректний стиль.')
    widget, wallpaper = data.get('widget', {}), data.get('wallpaper', {})
    if not isinstance(widget, dict) or not isinstance(wallpaper, dict):
        raise ValueError('Некоректні налаштування віджета або шпалер.')
    if widget.get('style') not in ('glass', 'neon', 'minimal', 'dotline') or wallpaper.get('scene') not in SCENES:
        raise ValueError('Невідомий стиль віджета або шпалер.')
    tint = data.get('tint', '')
    if not isinstance(tint, str) or (tint and not QColor(tint).isValid()):
        raise ValueError('Некоректний колір стилю.')
    source = wallpaper.get('source', '')
    if not isinstance(source, str) or len(source) > (65536 if wallpaper.get('scene')=='playlist' else 4096):
        raise ValueError('Некоректний шлях до шпалер.')
    if wallpaper.get('scene')=='playlist':
        from wallpaper_extras import parse_playlist
        parse_playlist(source)
    return dict(mode=data['mode'], density=number(data.get('density', 1), .25, 3),
                speed=number(data.get('speed', 1), .2, 2.5),
                effect_opacity=number(data.get('effect_opacity', 1), .1, 1),
                effects_enabled=bool(data.get('effects_enabled', True)), tint=tint,
                widget=dict(enabled=bool(widget.get('enabled', False)), style=widget['style'],
                    x=number(widget.get('x', 3), 0, 100), y=number(widget.get('y', 10), 0, 100),
                    scale=number(widget.get('scale', 1), .6, 1.6),
                    opacity=number(widget.get('opacity', .9), .2, 1), seconds=bool(widget.get('seconds', False))),
                wallpaper=dict(scene=wallpaper['scene'], source=source,
                    speed=number(wallpaper.get('speed', 1), .25, 2)))


def capture(controller):
    c = controller
    return validate(dict(mode=c.mode, density=c.density, speed=c.speed,
        effect_opacity=c.effect_opacity, effects_enabled=c.effects_enabled, tint=c.tint,
        widget={key: getattr(c.widgets, key) for key in ['enabled', 'style', 'x', 'y', 'scale', 'opacity', 'seconds']},
        wallpaper=dict(scene=c.settings.value('wallpaper_scene', 'aurora'),
            source=c.settings.value('wallpaper_source', ''), speed=c.settings.value('wallpaper_speed', 1))))


def apply(controller, data, remember=True):
    data = validate(data)
    c = controller
    if remember:
        c.settings.setValue('previous_appearance', json.dumps(capture(c)))
    c.set_mode(data['mode'])
    c.set_density(data['density'])
    for key in ['speed', 'effect_opacity', 'effects_enabled', 'tint']:
        setattr(c, key, data[key])
        c.settings.setValue(key, data[key])
    for key, value in data['widget'].items():
        c.widgets.configure(key, value)
    for key, value in data['wallpaper'].items():
        c.settings.setValue('wallpaper_'+key, value)


class StyleLibrary:
    def __init__(self, settings):
        self.settings = settings
        self.custom = {}
        try:
            stored = json.loads(settings.value('appearance_profiles', '{}'))
            if isinstance(stored, dict):
                for name, data in list(stored.items())[:20]:
                    try:
                        self.custom[self.valid_name(name)] = validate(data)
                    except (ValueError, TypeError, OverflowError):
                        continue
        except (ValueError, TypeError):
            pass

    @staticmethod
    def valid_name(name):
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 40 or name.strip() in BUILTINS:
            raise ValueError('Назва має містити від 1 до 40 символів і відрізнятися від готових стилів.')
        return name.strip()

    def get(self, name):
        return copy.deepcopy(BUILTINS[name] if name in BUILTINS else self.custom[name])

    def save(self, name, data):
        name = self.valid_name(name)
        if len(self.custom) >= 20 and name not in self.custom:
            raise ValueError('Можна зберегти до 20 власних стилів.')
        self.custom[name] = validate(data)
        self.persist()
        return name

    def remove(self, name):
        if name in self.custom:
            del self.custom[name]
            self.persist()

    def persist(self):
        self.settings.setValue('appearance_profiles', json.dumps(self.custom, ensure_ascii=False))
