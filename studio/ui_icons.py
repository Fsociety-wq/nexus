"""A small, original SVG icon family for the studio UI."""
from pathlib import Path
from PySide6.QtGui import QIcon

ICONS = {'Nothing Shell':'monitor','Святкові сцени':'sparkles','Екрани та автопауза':'monitor','Майстерня':'sparkles','Dotline · KDE':'palette','Стилі':'palette','Живі шпалери':'monitor','GIF на екрані':'image','Ефекти':'sparkles',
    'Скло':'layers','Віджети':'clock','GitHub-конфіги':'grid','Застосувати конфіг':'download',
    'Налаштування':'settings','Шрифти й іконки':'type','Анімації KDE':'motion','Оформлення KDE':'palette'}

def icon(name):
    return QIcon(str(Path(__file__).with_name('assets')/'ui'/(name+'.svg')))
