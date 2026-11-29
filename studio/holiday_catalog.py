"""Original seasonal scene recipes: eight collections, three variants each."""
from dataclasses import dataclass

PACKS={'newyear':'Новий рік','christmas':'Різдво','halloween':'Гелловін','valentine':'День закоханих',
       'easter':'Великдень','birthday':'День народження','ukrainian':'Українські свята','seasons':'Пори року'}
QUALITY={'light':{'name':'Легкий','count':70,'fps':20},'balanced':{'name':'Збалансований','count':125,'fps':30},'maximum':{'name':'Максимальний','count':210,'fps':60}}

@dataclass(frozen=True)
class Scene:
    id:str
    pack:str
    name:str
    parts:tuple
    colors:tuple
    extras:tuple=()
    wind:float=0

SCENES={}
def add(pack,key,name,parts,colors,extras=(),wind=0):
    scene=Scene('holiday_'+key,pack,name,tuple(parts),tuple(colors),tuple(extras),wind)
    SCENES[scene.id]=scene

add('newyear','snow_lights','Сніг і гірлянди',['snow','snow','star'],['#dcefff','#fff1bc','#a8d6ff'],['garland'])
add('newyear','fireworks','Ніч феєрверків',['confetti','star'],['#ffe39c','#ff9ec9','#9cdeff'],['fireworks'])
add('newyear','crystal','Кришталева зима',['crystal','snow'],['#cdf5ff','#ddd4ff','#ffffff'],['glow'])
add('christmas','christmas_stars','Різдвяні зорі',['star','star','snow'],['#ffdf99','#fff1ca','#e8f2ff'],['garland'])
add('christmas','quiet_christmas','Тихе Різдво',['snow','star'],['#f2ede3','#b8d6ee','#ffe1a2'],['glow'])
add('christmas','candlelight','Тепло свічок',['ember','star'],['#ffd093','#ffab70','#fff0cb'],['candles'])
add('halloween','bats','Кажани в тумані',['bat','star'],['#c7a6f0','#8799c6','#e7cbff'],['fog'])
add('halloween','pumpkins','Гарбузовий вечір',['pumpkin','ember'],['#ffa66b','#d988ee','#ffe3a6'],['fog'])
add('halloween','ghosts','Примарні вогники',['ghost','bokeh'],['#c7e9ff','#d3c4ff','#c4ffe4'],['fog'])
add('valentine','pink_hearts','Рожеві серця',['heart','heart','bokeh'],['#ff9fc6','#ffd5e4','#dcbbff'])
add('valentine','rose_petals','Пелюстки троянд',['petal','petal','star'],['#ff9dbb','#ffd3dc','#e37b9d'])
add('valentine','romantic_glow','Романтичне світло',['bokeh','bokeh','heart'],['#e2baff','#ffbbce','#ffd8b5'],['glow'])
add('easter','pysanky','Барвисті писанки',['egg','flower'],['#ffba9e','#a7dcb8','#e0b9f0'])
add('easter','spring_garden','Весняний сад',['flower','butterfly'],['#ffd3e2','#b9ecd2','#d9bdff'])
add('easter','sunny_spring','Сонячні метелики',['butterfly','star','flower'],['#ffe49f','#bce8c1','#ffcfb8'],['glow'])
add('birthday','balloons','Кульки й конфеті',['balloon','confetti','confetti'],['#ffb1ce','#a8dcff','#ffe09d'])
add('birthday','streamers','Святковий серпантин',['confetti','confetti','star'],['#d4bbff','#aee9db','#ffd19f'],['ribbons'])
add('birthday','birthday_wish','Твоє привітання',['balloon','confetti'],['#ffc5df','#b5dfff','#fff0af'],['greeting'])
add('ukrainian','blue_yellow','Синьо-жовті стрічки',['star','star'],['#63b5ff','#ffe17b','#b7dcff'],['ribbons'])
add('ukrainian','wheat','Золоті колоски',['wheat','star'],['#f5d18b','#ffe9ac','#8bc2ee'],['glow'])
add('ukrainian','ornament','Світловий орнамент',['star','bokeh'],['#8fcbff','#ffe29a','#e6efff'],['ornament'])
add('seasons','blizzard','М’яка хуртовина',['snow','snow','crystal'],['#dcefff','#f7fbff','#a8cde9'],wind=35)
add('seasons','sakura_garden','Квітуча сакура',['petal','petal','flower'],['#ffd2e5','#ffb6d1','#f8e2f1'])
add('seasons','autumn_rain','Осінній дощ',['leaf','leaf','rain'],['#ecc16d','#df8e60','#b0c8e2'],wind=-12)

LABELS={key:scene.name+' · '+PACKS[scene.pack] for key,scene in SCENES.items()}
