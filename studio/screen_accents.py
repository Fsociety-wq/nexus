"""Cursor ornament: transient positions only, no hooks, buttons or logging."""
from collections import deque
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QColor,QPen,QCursor,QRadialGradient


class ScreenAccents:
    def __init__(self,settings):
        self.settings=settings
        self.mode=str(settings.value('cursor_accent','off'))
        if self.mode not in ('off','halo','comet'):self.mode='off'
        self.color=str(settings.value('cursor_accent_color','#c6b3ef'))
        if not QColor(self.color).isValid():self.color='#c6b3ef'
        try:self.size=max(10,min(48,int(settings.value('cursor_accent_size',24))))
        except (ValueError,TypeError):self.size=24
        self.points=deque(maxlen=36);self.position=None;self.changed=True;self.dirty=True

    def configure(self,key,value):
        if key=='mode' and value not in ('off','halo','comet'):return
        if key=='color' and not QColor(value).isValid():return
        if key=='size':value=max(10,min(48,int(value)))
        if key not in ('mode','color','size'):return
        setattr(self,key,value)
        self.settings.setValue({'mode':'cursor_accent','color':'cursor_accent_color','size':'cursor_accent_size'}[key],value)
        self.changed=True
        if key=='mode':self.clear()

    def clear(self):self.points.clear();self.position=None;self.changed=True

    def update(self,now,position=None):
        self.dirty=self.changed;self.changed=False
        if self.mode=='off':return
        had_points=bool(self.points)
        position=QPointF(position if position is not None else QCursor.pos())
        while self.points and now-self.points[0][0]>.65:self.points.popleft()
        moved=self.position is None or position!=self.position
        if moved:self.points.append((now,position))
        self.dirty=self.dirty or moved or (self.mode=='comet' and (had_points or bool(self.points)))
        self.position=position

    def draw(self,painter,geometry,now):
        if self.mode=='off' or self.position is None:return
        painter.save();painter.setRenderHint(painter.RenderHint.Antialiasing)
        base=QColor(self.color);origin=QPointF(geometry.topLeft())
        if self.mode=='comet':
            points=list(self.points)
            for index in range(1,len(points)):
                age=max(0,now-points[index][0]);alpha=max(0,1-age/.65)
                c=QColor(base);c.setAlphaF(alpha*.6)
                pen=QPen(c,max(1,self.size*.22*alpha));pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen);painter.drawLine(points[index-1][1]-origin,points[index][1]-origin)
        else:
            pos=self.position-origin;r=self.size
            glow=QRadialGradient(pos,r)
            transparent=QColor(base);transparent.setAlpha(0)
            center=QColor(base);center.setAlpha(25)
            glow.setColorAt(0,center);glow.setColorAt(.65,center);glow.setColorAt(1,transparent)
            painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(glow);painter.drawEllipse(QRectF(pos.x()-r,pos.y()-r,2*r,2*r))
            edge=QColor(base);edge.setAlpha(130);painter.setBrush(Qt.BrushStyle.NoBrush);painter.setPen(QPen(edge,1.5))
            painter.drawEllipse(QRectF(pos.x()-r*.6,pos.y()-r*.6,r*1.2,r*1.2))
        painter.restore()
