"""Resolution-independent, bounded festive overlays made from original vectors."""
import hashlib,math,random
from collections import OrderedDict
from functools import lru_cache
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QColor,QPainterPath,QPen,QRadialGradient,QLinearGradient,QFont,QImage,QPainter
from holiday_catalog import SCENES,QUALITY


@lru_cache(maxsize=24)
def shape(kind):
    p=QPainterPath()
    if kind=='heart':
        p.moveTo(0,1);p.cubicTo(-1.8,-.2,-.9,-1.7,0,-.55);p.cubicTo(.9,-1.7,1.8,-.2,0,1)
    elif kind in ('petal','leaf'):
        p.moveTo(0,-1.2);p.cubicTo(1.5,-.8,1,1,0,1.2);p.cubicTo(-1,.5,-1.2,-.6,0,-1.2)
    elif kind=='bat':
        p.moveTo(0,-.2);p.cubicTo(-.6,-1.4,-1.1,-1.1,-1.8,-.3);p.quadTo(-1.1,-.5,-1,.5);p.quadTo(-.6,0,-.35,.7);p.lineTo(0,.4);p.lineTo(.35,.7);p.quadTo(.6,0,1,.5);p.quadTo(1.1,-.5,1.8,-.3);p.cubicTo(1.1,-1.1,.6,-1.4,0,-.2)
    elif kind=='ghost':
        p.moveTo(-.8,1);p.lineTo(-.8,-.1);p.cubicTo(-.8,-1.5,.8,-1.5,.8,-.1);p.lineTo(.8,1);p.lineTo(.4,.7);p.lineTo(0,1);p.lineTo(-.4,.7);p.closeSubpath()
    elif kind=='egg':
        p.moveTo(0,-1.35);p.cubicTo(-1,-1.2,-1.2,.5,-.65,1);p.cubicTo(-.3,1.5,.3,1.5,.65,1);p.cubicTo(1.2,.5,1,-1.2,0,-1.35)
    elif kind=='star':
        for i in range(10):
            a=-math.pi/2+i*math.pi/5;r=1 if i%2==0 else .4
            point=QPointF(math.cos(a)*r,math.sin(a)*r)
            if i==0:p.moveTo(point)
            else:p.lineTo(point)
        p.closeSubpath()
    elif kind=='crystal':
        p.moveTo(0,-1.5);p.lineTo(.75,0);p.lineTo(0,1.5);p.lineTo(-.75,0);p.closeSubpath()
    else:p.addEllipse(QRectF(-1,-1,2,2))
    return p


class HolidayRenderer:
    def __init__(self,scene,quality='balanced',intensity=.8,density=1,greeting='З Днем народження!',tint=''):
        if scene not in SCENES or quality not in QUALITY:raise ValueError('Невідома святкова сцена або якість.')
        self.scene=SCENES[scene];self.quality=quality
        self.intensity=max(.15,min(1,float(intensity)));self.density=max(.25,min(3,float(density)))
        self.greeting=str(greeting)[:80];self.time=0;self.seed=int(hashlib.sha256(scene.encode()).hexdigest()[:12],16)
        self.colors=[QColor(tint) if tint and QColor(tint).isValid() else QColor(c) for c in self.scene.colors]
        self.cache=OrderedDict();self.cache_bytes=0
        self.reset(1920,1080)

    def reset(self,width,height):
        self.width=max(1,width);self.height=max(1,height)
        factor=min(1.7,max(.6,math.sqrt(self.width*self.height/2073600)))
        count=min(600,max(16,int(QUALITY[self.quality]['count']*factor*self.density*(.35+.65*self.intensity))))
        rng=random.Random(self.seed)
        self.particles=[]
        for i in range(count):
            kind=self.scene.parts[i%len(self.scene.parts)]
            z=rng.uniform(.25,1)
            size=rng.uniform(6,16)*(.45+z)
            if kind in ('bat','ghost','pumpkin','egg','balloon'):size*=1.3
            if kind=='bokeh':size*=2
            if kind=='wheat':size*=2
            self.particles.append(dict(x=rng.random(),y=rng.uniform(.8,.98) if kind=='wheat' else rng.random(),z=z,size=size,
                kind=kind,phase=rng.random()*math.tau,angle=rng.uniform(-45,45),color=i%3))
        self.particles.sort(key=lambda p:p['z'])
        self.bursts=[(rng.uniform(.15,.85),rng.uniform(.12,.48),i%3) for i in range(4)]

    def tick(self,dt):
        dt=max(0,min(.2,float(dt)));self.time+=dt
        for p in self.particles:
            p['phase']+=dt
            kind,z=p['kind'],p['z']
            if kind=='wheat':continue
            if kind=='bat':p['x']+=dt*(.012+.018*z);p['y']+=math.sin(p['phase']*1.4)*dt*.003
            elif kind=='star':p['y']+=dt*.0006
            else:
                direction=-1 if kind in ('ember','balloon','bokeh','ghost') else 1
                speed=(.006+.018*z) if kind!='rain' else .12+.08*z
                p['y']+=dt*direction*speed
                p['x']+=dt*(self.scene.wind/1920+math.sin(p['phase']*.8)*.003)
                p['angle']+=dt*(6+z*12)
            if p['y']>1.06:p['y']=-.06
            if p['y']<-.08:p['y']=1.06
            if p['x']>1.08:p['x']=-.08
            if p['x']<-.08:p['x']=1.08

    def glow(self,p,x,y,r,color,alpha=45):
        c=QColor(color);c.setAlpha(alpha)
        p.setPen(Qt.PenStyle.NoPen)
        if self.quality=='light':p.setBrush(c)
        else:
            gradient=QRadialGradient(x,y,r);gradient.setColorAt(0,c)
            edge=QColor(c);edge.setAlpha(0);gradient.setColorAt(1,edge);p.setBrush(gradient)
        p.drawEllipse(QRectF(x-r,y-r,r*2,r*2))

    def draw(self,painter,width,height):
        if width<=0 or height<=0:return
        p=painter;p.save();p.setRenderHint(p.RenderHint.Antialiasing);p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
        scale=min(width/1920,height/1080);p.scale(scale,scale)
        w,h=width/scale,height/scale
        opacity=p.opacity()*self.intensity;p.setOpacity(opacity)
        extras=self.scene.extras
        if 'glow' in extras:
            for i in range(3):self.glow(p,w*(.15+i*.35),h*.85,110,self.colors[i],24)
        if 'fog' in extras:
            layers=1 if self.quality=='light' else 3
            for layer in range(layers):
                top=h-(105+layer*42)
                gradient=QLinearGradient(0,top,0,h)
                c=QColor(self.colors[layer%3]);c.setAlpha(0);gradient.setColorAt(0,c);c.setAlpha(20+layer*6);gradient.setColorAt(1,c)
                p.setBrush(gradient);p.setPen(Qt.PenStyle.NoPen)
                path=QPainterPath();path.moveTo(0,h)
                for x in range(0,int(w)+30,30):path.lineTo(x,top+math.sin(x/180+self.time*.17+layer)*24)
                path.lineTo(w,h);path.closeSubpath();p.drawPath(path)
        if 'ribbons' in extras:
            p.setBrush(Qt.BrushStyle.NoBrush)
            for row in range(2):
                color=QColor(self.colors[row]);color.setAlpha(65);p.setPen(QPen(color,7 if row==0 else 4))
                path=QPainterPath()
                for x in range(0,int(w)+20,20):
                    y=h*(.1 if row==0 else .9)+math.sin(x/190+self.time*.3+row)*24
                    if x==0:path.moveTo(x,y)
                    else:path.lineTo(x,y)
                p.drawPath(path)
        for particle in self.particles:
            p.save();z=particle['z'];kind=particle['kind'];phase=particle['phase'];size=particle['size']
            dpr=painter.device().devicePixelRatioF()
            p.translate(round(particle['x']*w*scale*dpr)/(scale*dpr),round(particle['y']*h*scale*dpr)/(scale*dpr))
            p.setOpacity(opacity*(.3+.65*z))
            color=self.colors[particle['color']]
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(color)
            if kind=='star':p.setOpacity(opacity*(.25+.55*(.5+.5*math.sin(phase))))
            if kind in ('confetti','leaf','petal','crystal','wheat','rain'):
                p.rotate(math.sin(phase*.7)*8 if kind=='wheat' else particle['angle'] if kind!='rain' else 0)
                p.scale(size,size)
                self.primitive(p,kind,phase,size,color,particle['color'])
            else:
                quantum=4 if kind=='bokeh' else 2
                quantized=max(quantum,round(size/quantum)*quantum)
                p.scale(quantized,quantized)
                image,bounds=self.sprite(kind,size,phase,particle['color'],scale*dpr)
                p.drawImage(bounds,image)
            p.restore()
        p.setOpacity(opacity)
        if 'garland' in extras:
            p.setBrush(Qt.BrushStyle.NoBrush);p.setPen(QPen(QColor('#839397'),1.2))
            path=QPainterPath()
            for x in range(0,int(w)+10,10):
                y=16+14*(.5+.5*math.sin(x/150))
                if x==0:path.moveTo(x,y)
                else:path.lineTo(x,y)
            p.drawPath(path)
            for i,x in enumerate(range(35,int(w),85)):
                y=22+14*(.5+.5*math.sin(x/150));color=self.colors[i%3]
                self.glow(p,x,y+8,18,color,42)
                p.setPen(Qt.PenStyle.NoPen);p.setBrush(color);p.drawEllipse(QRectF(x-3,y,6,12))
        if 'ornament' in extras:
            for side in [0,w-34]:
                for y in range(30,int(h)-20,52):
                    p.save();p.translate(side+17,y);p.setBrush(self.colors[(y//52)%2]);p.setPen(Qt.PenStyle.NoPen)
                    path=QPainterPath();path.moveTo(0,-8);path.lineTo(8,0);path.lineTo(0,8);path.lineTo(-8,0);path.closeSubpath();p.drawPath(path);p.restore()
        if 'candles' in extras:
            for i in range(3):
                x=45+i*58;y=h-52-i%2*12
                self.glow(p,x,y-55,52,self.colors[0],55)
                p.setBrush(QColor('#ecd3ac'));p.setPen(Qt.PenStyle.NoPen);p.drawRoundedRect(QRectF(x-10,y-35,20,55),5,5)
                p.setBrush(QColor('#ffdf9f'));p.drawEllipse(QRectF(x-5,y-55-math.sin(self.time*1.2+i)*2,10,20))
        if 'fireworks' in extras:self.fireworks(p,w,h)
        if 'greeting' in extras and self.greeting.strip() and self.time<12:
            fade=min(1,self.time+.2,max(0,(12-self.time)/2));p.setOpacity(opacity*fade)
            rect=QRectF(w*.5-min(720,w*.7)/2,h*.12,min(720,w*.7),100)
            p.setPen(QPen(QColor('#f2d6e5'),1));p.setBrush(QColor(36,30,49,210));p.drawRoundedRect(rect,22,22)
            p.setPen(QColor('#fff1dc'));p.setFont(QFont('Sans Serif',23))
            p.drawText(rect.adjusted(20,10,-20,-10),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,self.greeting)
        p.restore()

    def sprite(self,kind,size,phase,ci,device_scale):
        quantum=4 if kind=='bokeh' else 2
        quantized=max(quantum,round(size/quantum)*quantum)
        frames=8
        frequency=4 if kind=='butterfly' else 5 if kind=='bat' else 0
        frame=int((phase*frequency)%math.tau/math.tau*frames) if frequency else 0
        cache_key=(kind,quantized,frame,ci,round(device_scale,3))
        if cache_key in self.cache:
            self.cache.move_to_end(cache_key);return self.cache[cache_key]
        bounds=QRectF(-1.1,-1.5,2.2,4.7) if kind=='balloon' else QRectF(-2,-1.5,4,2.5) if kind=='bat' else QRectF(-2.4,-2.4,4.8,4.8) if kind=='bokeh' else QRectF(-1.7,-1.7,3.4,3.5)
        # A transparent border prevents clipping when a sprite rotates.
        bounds=bounds.adjusted(-.15,-.15,.15,.15)
        pixels=quantized*max(.1,device_scale)
        left=math.floor(bounds.x()*pixels);top=math.floor(bounds.y()*pixels)
        width=max(2,math.ceil(bounds.right()*pixels)-left);height=max(2,math.ceil(bounds.bottom()*pixels)-top)
        bounds=QRectF(left/pixels,top/pixels,width/pixels,height/pixels)
        image=QImage(width,height,QImage.Format.Format_ARGB32_Premultiplied);image.fill(0)
        local=QPainter(image);local.setRenderHint(QPainter.RenderHint.Antialiasing)
        local.scale(pixels,pixels);local.translate(-bounds.x(),-bounds.y())
        local.setPen(Qt.PenStyle.NoPen);local.setBrush(self.colors[ci])
        representative=frame*math.tau/frames/frequency if frequency else 0
        self.primitive(local,kind,representative,quantized,self.colors[ci],ci)
        local.end()
        cost=width*height*4
        self.cache[cache_key]=(image,bounds);self.cache_bytes+=cost
        while len(self.cache)>192 or (self.cache_bytes>16_000_000 and len(self.cache)>1):
            old,_=self.cache.popitem(last=False)[1];self.cache_bytes-=old.sizeInBytes()
        return image,bounds

    def primitive(self,p,kind,phase,size,color,ci):
        if kind=='snow':
            if size>13 and self.quality!='light':
                p.setPen(QPen(color,.1));p.setBrush(Qt.BrushStyle.NoBrush)
                for a in range(0,180,60):
                    p.save();p.rotate(a);p.drawLine(QPointF(0,-1),QPointF(0,1));p.drawLine(QPointF(-.28,-.55),QPointF(0,-.3));p.drawLine(QPointF(.28,-.55),QPointF(0,-.3));p.restore()
            else:p.drawEllipse(QRectF(-.3,-.3,.6,.6))
        elif kind=='star':
            p.drawPath(shape('star'))
        elif kind=='bokeh':self.glow(p,0,0,2.2,color,50)
        elif kind=='rain':
            c=QColor(color);c.setAlpha(110);p.setPen(QPen(c,.1));p.drawLine(QPointF(.3,-2),QPointF(-.3,2))
        elif kind=='confetti':p.drawRoundedRect(QRectF(-.35,-.7,.7,1.4),.12,.12)
        elif kind=='ember':
            self.glow(p,0,0,1.7,color,45);p.setBrush(color);p.drawEllipse(QRectF(-.15,-.35,.3,.7))
        elif kind=='butterfly':
            wing=.3+.7*abs(math.sin(phase*4))
            for side in (-1,1):
                p.save();p.scale(side*wing,1);p.drawEllipse(QRectF(0,-.9,1.3,1.3));p.drawEllipse(QRectF(0,.15,.9,.9));p.restore()
            p.setPen(QPen(QColor('#fff6e0'),.08));p.drawLine(QPointF(0,-.5),QPointF(0,.85))
        elif kind=='flower':
            for a in range(0,360,72):p.save();p.rotate(a);p.drawEllipse(QRectF(-.32,-1,.64,.9));p.restore()
            p.setBrush(self.colors[(ci+1)%3]);p.drawEllipse(QRectF(-.27,-.27,.54,.54))
        elif kind=='balloon':
            p.drawEllipse(QRectF(-.8,-1.2,1.6,2))
            p.setPen(QPen(color,.045));path=QPainterPath();path.moveTo(0,.8);path.cubicTo(-.4,1.8,.4,2.3,0,3);p.drawPath(path)
            p.setBrush(QColor(255,255,255,80));p.setPen(Qt.PenStyle.NoPen);p.drawEllipse(QRectF(-.45,-.8,.2,.55))
        elif kind=='pumpkin':
            p.drawEllipse(QRectF(-1,-.8,2,1.6));p.setPen(QPen(QColor('#95664d'),.12));p.drawArc(QRectF(-.7,-.8,1.4,1.6),-80*16,160*16)
            p.setPen(QPen(QColor('#b7d29c'),.16));p.drawLine(QPointF(0,-.75),QPointF(.15,-1.2))
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#fff1bb'));p.drawEllipse(QRectF(-.5,-.2,.2,.2));p.drawEllipse(QRectF(.3,-.2,.2,.2))
        elif kind=='ghost':
            p.drawPath(shape(kind));p.setBrush(QColor('#555572'));p.drawEllipse(QRectF(-.38,-.3,.15,.22));p.drawEllipse(QRectF(.22,-.3,.15,.22))
        elif kind=='bat':
            p.scale(1,.7+.3*abs(math.sin(phase*5)));p.drawPath(shape(kind))
        elif kind=='egg':
            p.drawPath(shape(kind));p.setPen(QPen(self.colors[(ci+1)%3],.17));p.drawLine(QPointF(-.72,0),QPointF(.72,0));p.drawLine(QPointF(-.6,.48),QPointF(.6,.48))
            p.setPen(QPen(QColor('#fff9df'),.1));p.drawLine(QPointF(0,-.8),QPointF(0,-.25));p.drawLine(QPointF(-.23,-.52),QPointF(.23,-.52))
        elif kind=='wheat':
            p.setPen(QPen(color,.06));p.drawLine(QPointF(0,1.6),QPointF(0,-1.3));p.setPen(Qt.PenStyle.NoPen)
            for i in range(5):
                for side in [-1,1]:p.save();p.translate(side*.18,-1+i*.35);p.rotate(side*40);p.drawEllipse(QRectF(-.13,-.32,.26,.55));p.restore()
        elif kind=='crystal':
            p.setBrush(QColor(color.red(),color.green(),color.blue(),35));p.setPen(QPen(color,.07));p.drawPath(shape(kind));p.drawLine(QPointF(0,-1.5),QPointF(0,1.5))
        else:
            p.drawPath(shape(kind))
            if kind=='leaf':p.setPen(QPen(QColor('#bc7e48'),.07));p.drawLine(QPointF(0,-.8),QPointF(0,.8))

    def fireworks(self,p,w,h):
        rays={'light':16,'balanced':28,'maximum':44}[self.quality]
        count=2 if self.quality=='light' else 3
        p.save();p.setBrush(Qt.BrushStyle.NoBrush)
        for i,(nx,ny,ci) in enumerate(self.bursts[:count]):
            phase=(self.time+i*2.2)%7
            if not .8<phase<3.7:continue
            age=phase-.8;radius=math.sqrt(age/2.9)*170;alpha=1-age/2.9
            color=QColor(self.colors[ci]);color.setAlphaF(max(0,alpha*.9));p.setPen(QPen(color,1.8))
            for ray in range(rays):
                angle=ray*math.tau/rays
                x=nx*w+math.cos(angle)*radius;y=ny*h+math.sin(angle)*radius+age*age*13
                p.drawLine(QPointF(x,y),QPointF(x-math.cos(angle)*(40*alpha+6),y-math.sin(angle)*(40*alpha+6)))
        p.restore()
