.pragma library

function sceneAtHour(hour) {
    return hour >= 6 && hour < 18 ? "ocean" : hour >= 18 && hour < 22 ? "sunset" : "stars";
}

function parseQueue(source) {
    var empty = {items: [], minutes: 10};
    try {
        var value = JSON.parse(source);
        if (!value || !Array.isArray(value.items) || value.items.length < 1 || value.items.length > 20 ||
            !Number.isInteger(value.minutes) || value.minutes < 1 || value.minutes > 1440) return empty;
        for (var i = 0; i < value.items.length; ++i) {
            var item = value.items[i];
            if (!item || ["image", "gif", "video"].indexOf(item.kind) < 0 ||
                typeof item.source !== "string" || item.source.length > 4096 || !/^file:\/\/\//.test(item.source)) return empty;
        }
        return value;
    } catch (error) { return empty; }
}
