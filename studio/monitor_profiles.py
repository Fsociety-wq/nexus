"""Per-connector particle choices and manual wallpaper pause bookkeeping."""
import json
from styles import MODES


class MonitorProfiles:
    def __init__(self,settings):
        self.settings=settings
        try:value=json.loads(str(settings.value('monitor_profiles','{}')))
        except (TypeError,ValueError):value={}
        self.profiles={}
        if isinstance(value,dict):
            for name,row in list(value.items())[:32]:
                if isinstance(name,str) and isinstance(row,dict) and isinstance(row.get('mode'),str) and row['mode'] in MODES|{'inherit'}:
                    self.profiles[name]={'mode':row['mode'],'enabled':bool(row.get('enabled',True))}
        try:self.pauses=json.loads(str(settings.value('monitor_wallpaper_pauses','{}')))
        except (TypeError,ValueError):self.pauses={}
        if not isinstance(self.pauses,dict):self.pauses={}

    def get(self,name):return self.profiles.get(name,{'mode':'inherit','enabled':True})

    def set(self,name,mode,enabled):
        if not isinstance(name,str) or not name or len(name)>256 or not isinstance(mode,str) or mode not in MODES|{'inherit'}:raise ValueError('Некоректний профіль екрана.')
        self.profiles[name]={'mode':mode,'enabled':bool(enabled)}
        self.settings.setValue('monitor_profiles',json.dumps(self.profiles,ensure_ascii=False))

    def reset(self,name):
        self.profiles.pop(name,None)
        self.settings.setValue('monitor_profiles',json.dumps(self.profiles,ensure_ascii=False))

    def paused(self,name=None):
        return bool(self.pauses.get(name or '*',self.pauses.get('*',self.settings.value('wallpaper_paused',False,type=bool))))

    def set_paused(self,name,value):
        if name is None:self.pauses={'*':bool(value)};self.settings.setValue('wallpaper_paused',bool(value))
        else:self.pauses[name]=bool(value)
        self.settings.setValue('monitor_wallpaper_pauses',json.dumps(self.pauses))


def desktop_filter(target):
    if target is None:return ''
    if not isinstance(target,dict):raise ValueError('Некоректна ціль екрана.')
    name=target.get('name');geometry=target.get('geometry')
    if not isinstance(name,str) or not isinstance(geometry,list) or len(geometry)!=4 or any(not isinstance(v,int) for v in geometry):
        raise ValueError('Не вдалося визначити екран.')
    return f'''var target={json.dumps(target)};
        var connector=typeof screenForConnector==='function'?screenForConnector(target.name):-1;
        ds=ds.filter(function(d){{
            if(connector>=0)return d.screen===connector;
            var r=screenGeometry(d.screen),g=target.geometry;
            return Math.abs(r.x-g[0])<1&&Math.abs(r.y-g[1])<1&&Math.abs(r.width-g[2])<1&&Math.abs(r.height-g[3])<1;
        }});
        if(ds.length!==1)throw new Error("Екран не знайдено однозначно. Онови список екранів; для дзеркальних екранів обери всі.");'''
