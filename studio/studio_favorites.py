"""Small persisted collections; malformed settings fall back to an empty list."""
import json


def read(settings,kind):
    try:
        value=json.loads(str(settings.value('favorites/'+kind,'[]')))
        return set(value) if isinstance(value,list) and all(isinstance(x,str) for x in value) else set()
    except (ValueError,TypeError):return set()


def toggle(settings,kind,name):
    items=read(settings,kind)
    if name in items:items.remove(name)
    else:items.add(name)
    settings.setValue('favorites/'+kind,json.dumps(sorted(items),ensure_ascii=False))
    return items
