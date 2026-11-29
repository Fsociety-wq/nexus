"""Build original vector theme assets and their PNG previews; no downloaded art."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import json,sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage,QPainter,QColor,QPen,QFont
from PySide6.QtCore import QRectF,Qt
from PySide6.QtSvg import QSvgRenderer

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from dot_matrix import draw_time
ROOT=Path(__file__).resolve().parent.parent/'assets/dotline'
ID='local.seasonal.dotline';ICONS='seasonal-dotline';PLASMA='seasonal-dotline'

def save(relative,text):
 p=ROOT/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)

def meta(name,id,structure=None):
 d={'KPlugin':{'Id':id,'Name':name,'Description':'Original monochrome theme with red accents, inspired by Nothing OS. Independent project.','Version':'2.0.0','License':'MIT','Authors':[{'Name':'Desktop Studio'}]}}
 if structure:d['KPackageStructure']=structure
 return json.dumps(d,ensure_ascii=False,indent=2)

save(f'plasma/look-and-feel/{ID}/metadata.json',meta('Dotline · Nothing-inspired',ID,'Plasma/LookAndFeel'))
save(f'plasma/look-and-feel/{ID}/contents/defaults','''[kdeglobals][KDE]
widgetStyle=Breeze

[kdeglobals][General]
ColorScheme=SeasonalDotline

[kdeglobals][Icons]
Theme=seasonal-dotline

[plasmarc][Theme]
name=seasonal-dotline

[kwinrc][org.kde.kdecoration2]
library=org.kde.breeze
theme=Breeze
''')
# Original KColorScheme values, using documented KDE groups.
text='[General]\nName=Dotline\nColorScheme=SeasonalDotline\nshadeSortColumn=true\n\n[KDE]\ncontrast=4\n\n'
for group,bg,fg in [('Window','22,22,22','241,240,236'),('View','16,16,16','241,240,236'),('Button','39,39,39','245,244,240'),('Selection','174,38,33','255,255,255'),('Tooltip','30,30,30','245,244,240'),('Complementary','17,17,17','241,240,236'),('Header','27,27,27','241,240,236')]:
 text+=f'[Colors:{group}]\nBackgroundNormal={bg}\nBackgroundAlternate=32,32,32\nForegroundNormal={fg}\nForegroundInactive=171,171,171\nForegroundActive=255,106,96\nForegroundLink=255,106,96\nForegroundVisited=209,174,170\nForegroundNegative=255,106,96\nForegroundNeutral=229,199,152\nForegroundPositive=166,206,177\nDecorationFocus=230,68,57\nDecorationHover=220,220,216\n\n'
text+='''[ColorEffects:Disabled]
Color=76,76,76
ColorAmount=0
ColorEffect=0
ContrastAmount=0.65
ContrastEffect=1
IntensityAmount=0.1
IntensityEffect=2

[ColorEffects:Inactive]
ChangeSelectionColor=true
Enable=false
Color=112,112,112
ColorAmount=0
ColorEffect=0
ContrastAmount=0.1
ContrastEffect=2
IntensityAmount=0
IntensityEffect=0

[WM]
activeBackground=22,22,22
activeForeground=241,240,236
activeBlend=241,240,236
inactiveBackground=27,27,27
inactiveForeground=160,160,160
inactiveBlend=160,160,160
'''
save('color-schemes/SeasonalDotline.colors',text)
save(f'plasma/desktoptheme/{PLASMA}/metadata.json',meta('Dotline',PLASMA,'Plasma/Theme'))
save(f'plasma/desktoptheme/{PLASMA}/colors',text)
save(f'plasma/desktoptheme/{PLASMA}/plasmarc','''[Settings]
FallbackTheme=default

[BlurBehindEffect]
enabled=false

[AdaptiveTransparency]
enabled=false
''')
# Original white outlines on transparent backgrounds. Breeze Dark fills remaining names.
shapes={
 'folder':'M16 25V18h13l5 5h14v23H16Z',
 'home':'M16 31 32 18l16 13M21 28v19h22V28M29 47V35h7v12',
 'terminal':'m19 23 10 9-10 9M34 42h12',
 'browser':'M49 32a17 17 0 1 1-34 0 17 17 0 0 1 34 0ZM15 32h34M32 15c-10 10-10 24 0 34M32 15c10 10 10 24 0 34',
 'settings':'M19 22h26M19 32h26M19 42h26M27 18v8M38 28v8M27 38v8',
 'file':'M21 15h15l9 9v25H21ZM35 15v11h10M27 33h12M27 39h12',
 'image':'M16 19h32v27H16ZM18 42l11-12 7 7 5-5 7 10M38 25h1',
 'video':'m27 22 15 10-15 10ZM17 17h30v30H17Z',
 'music':'M26 40V21l18-4v20M26 25l18-4M26 40c0 7-12 7-12 0s12-7 12 0ZM44 37c0 7-12 7-12 0s12-7 12 0Z',
 'trash':'M21 22h22l-2 25H23ZM18 22h28M26 22v-6h12v6M28 28v13M36 28v13',
 'apps':'M18 18h10v10H18ZM36 18h10v10H36ZM18 36h10v10H18ZM36 36h10v10H36Z',
 'clock':'M49 32a17 17 0 1 1-34 0 17 17 0 0 1 34 0ZM32 21v12l8 5',
 'download':'M32 16v24m-10-10 10 10 10-10M19 43v6h26v-6',
 'power':'M32 14v18M23 19a17 17 0 1 0 18 0',
}
shapes.update({
 'chat':'M16 18h32v24H28l-10 7v-7h-2Z M23 27h18M23 34h12',
 'code':'m25 22-11 10 11 10m14-20 11 10-11 10m-5-25-5 30',
 'game':'M22 24h20l9 19c2 7-6 10-10 3l-4-5H27l-4 5c-4 7-12 4-10-3ZM23 29v10m-5-5h10M40 30h1m4 6h1',
 'mail':'M15 20h34v26H15Zm0 0 17 15 17-15',
 'camera':'M14 24h10l4-7h10l4 7h8v24H14ZM41 35a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
 'network':'M12 25q20-18 40 0M19 33q13-12 26 0M26 41q6-6 12 0M32 49h.1',
 'volume':'M16 27h9l12-10v30L25 37h-9ZM44 24q9 8 0 16M49 18q15 14 0 28',
 'battery':'M15 22h32v22H15ZM48 28h4v10h-4M22 28v10m8-10v10m8-10v10',
 'bluetooth':'M29 14v36l16-12-27-19m0 26 27-19-16-12',
 'search':'M40 28a13 13 0 1 1-26 0 13 13 0 0 1 26 0Zm-4 10 14 14',
 'lock':'M19 29h26v21H19ZM24 29v-9a8 8 0 0 1 16 0v9M32 37v6',
 'edit':'m18 39 24-24 8 8-24 24-12 3ZM37 20l8 8',
 'archive':'M16 16h32v32H16ZM29 16v32M29 24h7m-7 8h7m-7 8h7',
})
index='[Icon Theme]\nName=Dotline\nComment=White minimal outlines; uncovered icons inherit Breeze Dark\nInherits=breeze-dark,hicolor\nDirectories=scalable/apps,scalable/places,scalable/mimetypes,scalable/categories,scalable/status,scalable/actions\n\n'
for directory in ['apps','places','mimetypes','categories','status','actions']:
 index+=f'[scalable/{directory}]\nSize=64\nType=Scalable\nMinSize=16\nMaxSize=256\nContext='+{'apps':'Applications','places':'Places','mimetypes':'MimeTypes','categories':'Categories','status':'Status','actions':'Actions'}[directory]+'\n\n'
save(f'icons/{ICONS}/index.theme',index)
aliases={
 'folder':('places',['folder','folder-documents','folder-download','folder-pictures','folder-videos','folder-music','folder-desktop']),
 'home':('places',['user-home','user-desktop']),
 'terminal':('apps',['utilities-terminal','org.kde.konsole','konsole','kitty','Alacritty','org.wezfurlong.wezterm']),
 'browser':('apps',['applications-internet','firefox','org.mozilla.firefox','chromium','google-chrome','brave-browser']),
 'settings':('apps',['systemsettings','preferences-system','org.kde.systemsettings','preferences-desktop']),
 'file':('mimetypes',['text-x-generic','application-x-zerosize','application-pdf']),
 'image':('mimetypes',['image-x-generic']),
 'video':('mimetypes',['video-x-generic']),
 'music':('mimetypes',['audio-x-generic']),
 'trash':('places',['user-trash','user-trash-full']),
 'apps':('categories',['applications-all','applications-system','applications-utilities']),
 'clock':('apps',['preferences-system-time','org.kde.kclock']),
 'download':('apps',['org.kde.discover','plasmadiscover']),
 'power':('apps',['system-shutdown','system-reboot']),
}
aliases.update({
 'chat':('apps',['telegram','org.telegram.desktop','discord','vesktop','signal','org.signal.Signal']),
 'code':('apps',['code','visual-studio-code','com.visualstudio.code','kate','org.kde.kate','org.kde.kwrite']),
 'game':('apps',['steam','com.valvesoftware.Steam','lutris','net.lutris.Lutris','org.prismlauncher.PrismLauncher']),
 'mail':('apps',['thunderbird','org.mozilla.Thunderbird','kmail','org.kde.kmail']),
 'camera':('apps',['spectacle','org.kde.spectacle','org.kde.gwenview','gwenview']),
 'archive':('apps',['ark','org.kde.ark']),
})
aliases['folder'][1].extend(['org.kde.dolphin','system-file-manager'])
aliases['video'][1].extend(['vlc','org.videolan.VLC','mpv','io.mpv.Mpv'])
aliases['music'][1].extend(['spotify','com.spotify.Client','org.kde.elisa','elisa'])
# Application aliases belong in Apps, regardless of the archetype's MIME context.
app_names={'org.kde.dolphin','system-file-manager','vlc','org.videolan.VLC','mpv','io.mpv.Mpv','spotify','com.spotify.Client','org.kde.elisa','elisa'}
for shape,(context,names) in aliases.items():
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><path d="{shapes[shape]}" stroke="#fafafa" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
 for name in names:save(f'icons/{ICONS}/scalable/{"apps" if name in app_names else context}/{name}.svg',svg)
for shape,context,names in [
 ('network','status',['network-wireless','network-wireless-connected-100','network-wireless-connected-75','network-wireless-connected-50','network-wireless-connected-25']),
 ('volume','status',['audio-volume-high','audio-volume-medium','audio-volume-low']),
 ('battery','status',['battery-full','battery-100','battery-full-charged','battery-full-charging']),
 ('bluetooth','status',['bluetooth-active','bluetooth']),
 ('search','actions',['edit-find','system-search']),('lock','actions',['system-lock-screen']),
 ('edit','actions',['document-edit']),('settings','actions',['configure']),
 ('power','actions',['system-shutdown','system-reboot'])]:
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><path d="{shapes[shape]}" stroke="#fafafa" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
 for name in names:save(f'icons/{ICONS}/scalable/{context}/{name}.svg',svg)
# Original wallpaper: sparse dots, offset arcs, one red signal.
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080"><rect width="1920" height="1080" fill="#101010"/>']
for row in range(30):
 for col in range(38):
  x=980+col*22;y=200+row*22
  opacity=.16 if ((x-1350)**2+(y-520)**2)<260**2 else .045
  parts.append(f'<circle cx="{x}" cy="{y}" r="2.3" fill="#f1f0ec" opacity="{opacity}"/>')
parts+=['<path d="M1440 240a280 280 0 1 0 0 560" fill="none" stroke="#eeede8" stroke-width="16" stroke-linecap="round"/>','<path d="M1434 322a195 195 0 1 0 0 390" fill="none" stroke="#404040" stroke-width="8" stroke-linecap="round"/>','<circle cx="1535" cy="520" r="24" fill="#e64439"/>','<path d="M152 890h135" stroke="#e64439" stroke-width="7" stroke-linecap="round"/>']
letters={'D':['11110','10001','10001','10001','10001','10001','11110'],'O':['01110','10001','10001','10001','10001','10001','01110'],'T':['11111','00100','00100','00100','00100','00100','00100'],'L':['10000','10000','10000','10000','10000','10000','11111'],'I':['11111','00100','00100','00100','00100','00100','11111'],'N':['10001','11001','11001','10101','10011','10011','10001'],'E':['11111','10000','10000','11110','10000','10000','11111']}
for i,letter in enumerate('DOTLINE'):
 for y,line in enumerate(letters[letter]):
  for x,value in enumerate(line):
   if value=='1':parts.append(f'<circle cx="{155+i*69+x*11}" cy="{735+y*11}" r="3.6" fill="#eeede8"/>')
parts.append('</svg>')
wallsvg=''.join(parts)
save(f'wallpapers/{ID}/metadata.json',meta('Dotline',ID,'Wallpaper/Images'))
save(f'wallpapers/{ID}/contents/images/1920x1080.svg',wallsvg)
app=QApplication.instance() or QApplication([])
wall=QImage(1920,1080,QImage.Format.Format_RGB32);p=QPainter(wall);QSvgRenderer(wallsvg.encode()).render(p);p.end()
wall.save(str(ROOT/f'wallpapers/{ID}/contents/images/1920x1080.png'))
wall4k=QImage(3840,2160,QImage.Format.Format_RGB32);p=QPainter(wall4k);QSvgRenderer(wallsvg.encode()).render(p);p.end()
wall4k.save(str(ROOT/f'wallpapers/{ID}/contents/images/3840x2160.png'))
# Illustrated composition, not a screenshot of a user's desktop.
preview=wall.copy();p=QPainter(preview);p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setBrush(QColor('#1b1b1b'));p.setPen(QPen(QColor('#3a3a3a'),2));p.drawRoundedRect(QRectF(680,175,660,480),26,26)
p.setPen(QColor('#eeeeea'));p.setFont(QFont('Sans Serif',18));p.drawText(720,223,'Файли')
p.setPen(QPen(QColor('#555555'),1));p.drawLine(700,248,1320,248)
p.setPen(QColor('#cdcdc9'));p.setFont(QFont('Sans Serif',16));p.drawText(722,290,'Домівка');p.drawText(720,340,'Документи');p.drawText(720,390,'Завантаження')
for i,name in enumerate(['Папка','Фото','Музика']):
 rect=QRectF(950+(i%2)*160,300+(i//2)*150,66,66)
 svg=(ROOT/f'icons/{ICONS}/scalable/places/folder.svg').read_bytes();QSvgRenderer(svg).render(p,rect)
 p.setPen(QColor('#eeeeea'));p.drawText(QRectF(rect.x()-20,rect.y()+80,106,30),Qt.AlignmentFlag.AlignCenter,name)
draw_time(p,QRectF(145,300,400,105),'12:48')
p.setPen(QColor('#e6685f'));p.setFont(QFont('Sans Serif',16));p.drawText(150,447,'НЕДІЛЯ / 29 ЛИСТОПАДА')
p.setBrush(QColor('#1b1b1b'));p.setPen(QPen(QColor('#373737'),1));p.drawRoundedRect(QRectF(610,970,700,74),37,37)
for i,shape in enumerate(['apps','home','browser','terminal','settings']):
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><path d="{shapes[shape]}" fill="none" stroke="#fafafa" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/></svg>'
 QSvgRenderer(svg.encode()).render(p,QRectF(665+i*115,980,52,52))
p.setPen(QColor('#949494'));p.setFont(QFont('Sans Serif',13));p.drawText(58,1042,'DOTLINE / ВІЗУАЛЬНИЙ ПРИКЛАД / НЕ ЗМІНЮЄ РОЗТАШУВАННЯ ПАНЕЛЕЙ')
p.end()
preview.save(str(ROOT/'preview.png'))
folder=ROOT/f'plasma/look-and-feel/{ID}/contents/previews';folder.mkdir(parents=True,exist_ok=True)
preview.scaledToWidth(960,Qt.TransformationMode.SmoothTransformation).save(str(folder/'preview.png'))
preview.save(str(folder/'fullscreenpreview.jpg'),'JPG',90)
save('LICENSE','''MIT License

Copyright (c) 2026 Desktop Studio contributors

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Original assets. Nothing and Nothing OS are names of their respective owners. This independent theme is not affiliated with or endorsed by Nothing. Breeze fallback components retain their own licenses and are not bundled here.
''')
license_text=(ROOT/'LICENSE').read_text()
for component in [ROOT/f'plasma/look-and-feel/{ID}',ROOT/f'plasma/desktoptheme/{PLASMA}',ROOT/f'icons/{ICONS}',ROOT/f'wallpapers/{ID}']:
 (component/'LICENSE').write_text(license_text)
print('Built',ROOT)
