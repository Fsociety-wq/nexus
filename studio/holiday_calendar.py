"""Opt-in local holiday calendar and annual personal events."""
import json,math,uuid
from datetime import date,timedelta
from holiday_catalog import SCENES,QUALITY


def orthodox_easter(year):
    a=year%19;b=year%4;c=year%7
    d=(19*a+15)%30;e=(2*b+4*c-d+34)%7
    value=d+e+114
    return date(year,value//31,value%31+1)+timedelta(days=year//100-year//400-2)


def builtin_scene(today):
    md=(today.month,today.day)
    if md in {(12,31),(1,1),(1,2)}:return 'holiday_snow_lights'
    if md in {(12,24),(12,25),(12,26)}:return 'holiday_christmas_stars'
    if md==(10,31):return 'holiday_bats'
    if md==(2,14):return 'holiday_pink_hearts'
    if md in {(1,22),(6,28),(8,23),(8,24)}:return 'holiday_blue_yellow'
    if today==orthodox_easter(today.year):return 'holiday_pysanky'
    return None


def validate_event(value):
    if not isinstance(value,dict):raise ValueError('Некоректна подія.')
    title=value.get('title','').strip() if isinstance(value.get('title'),str) else ''
    month,day=value.get('month'),value.get('day')
    if not title or len(title)>60 or not isinstance(month,int) or not isinstance(day,int) or isinstance(month,bool) or isinstance(day,bool):raise ValueError('Вкажи назву й дату події.')
    try:date(2000,month,day)
    except ValueError:raise ValueError('Такої дати немає.')
    scene=value.get('scene')
    if not isinstance(scene,str) or scene not in SCENES:raise ValueError('Вибери святкову сцену.')
    message=value.get('message','')
    if not isinstance(message,str) or len(message)>80:raise ValueError('Привітання має містити до 80 символів.')
    identifier=value.get('id')
    if not isinstance(identifier,str) or not identifier or len(identifier)>64:identifier=uuid.uuid4().hex
    return dict(id=identifier,title=title,month=month,day=day,scene=scene,message=message)


class HolidayCalendar:
    def __init__(self,settings):
        self.settings=settings
        self.enabled=settings.value('holidays/calendar',False,type=bool)
        self.quality=str(settings.value('holidays/quality','balanced'))
        if self.quality not in QUALITY:self.quality='balanced'
        try:self.intensity=float(settings.value('holidays/intensity',.8))
        except (TypeError,ValueError):self.intensity=.8
        if not math.isfinite(self.intensity):self.intensity=.8
        self.intensity=max(.15,min(1,self.intensity))
        self.greeting=str(settings.value('holidays/greeting','З Днем народження!'))[:80]
        self.events=[]
        try:
            values=json.loads(str(settings.value('holidays/events','[]')))
            if isinstance(values,list):
                for value in values[:50]:
                    try:self.events.append(validate_event(value))
                    except (ValueError,TypeError):pass
        except (TypeError,ValueError):pass

    def configure(self,quality=None,intensity=None,greeting=None):
        if quality is not None:
            if quality not in QUALITY:raise ValueError('Невідомий режим якості.')
            self.quality=quality;self.settings.setValue('holidays/quality',quality)
        if intensity is not None:
            intensity=float(intensity)
            if not math.isfinite(intensity):raise ValueError('Некоректна насиченість.')
            self.intensity=max(.15,min(1,intensity));self.settings.setValue('holidays/intensity',self.intensity)
        if greeting is not None:
            self.greeting=str(greeting)[:80];self.settings.setValue('holidays/greeting',self.greeting)

    def personal(self,today):
        return next((event for event in reversed(self.events) if (event['month'],event['day'])==(today.month,today.day)),None)

    def scene_for(self,today):
        if not self.enabled:return None
        event=self.personal(today)
        return event['scene'] if event else builtin_scene(today)

    def message_for(self,today):
        event=self.personal(today) if self.enabled else None
        return event['message'] if event and event['message'] else self.greeting

    def set_enabled(self,value):
        self.enabled=bool(value);self.settings.setValue('holidays/calendar',self.enabled)

    def add(self,value):
        if len(self.events)>=50:raise ValueError('Можна додати до 50 подій.')
        event=validate_event(value);self.events.append(event);self.save();return event

    def remove(self,identifier):
        self.events=[event for event in self.events if event['id']!=identifier];self.save()

    def save(self):self.settings.setValue('holidays/events',json.dumps(self.events,ensure_ascii=False))
