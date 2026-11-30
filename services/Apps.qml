pragma Singleton
import QtQuick
import Quickshell
import "Search.js" as Search

Singleton {
    id: root
    readonly property var entries: DesktopEntries.applications.values.filter(app => app.id.replace(/\.desktop$/, '')!=='nothing-studio').concat([{id:'nothing-studio.desktop',name:'Nothing Studio · Кастомізація',genericName:'Desktop customization',comment:'Ефекти, шпалери, свята й оформлення',icon:'preferences-desktop-theme',categories:['Settings','Utility'],keywords:['studio','кастом','шпалери','ефекти'],noDisplay:false}])
    readonly property var pinned: Settings.values.favorites.map(id => entries.find(app => idOf(app) === id)).filter(app => app && !app.noDisplay)
    property string error: ''
    property bool launching: false
    function idOf(entry) {
        return entry.id.replace(/\.desktop$/, '');
    }
    function favorite(entry) {
        return Settings.values.favorites.indexOf(idOf(entry)) >= 0;
    }
    function toggleFavorite(entry) {
        if (Settings.pending)
            return;
        const id = idOf(entry);
        const items = Settings.values.favorites.slice();
        const index = items.indexOf(id);
        if (index >= 0)
            items.splice(index, 1);
        else if (items.length < 24)
            items.push(id);
        Settings.setValue('favorites', items);
    }
    function search(query, category) {
        const favorites = Settings.values.favorites, recents = Settings.values.recents;
        const ranked = [];
        for (const app of entries) {
            const id = idOf(app);
            if (app.noDisplay)
                continue;
            if (category && category !== 'All' && (category === 'Favorites' ? favorites.indexOf(id) < 0 : category === 'Recent' ? recents.indexOf(id) < 0 : app.categories.indexOf(category) < 0))
                continue;
            const score = Search.score(app, query);
            if (score >= 0)
                ranked.push({
                    app: app,
                    score: score
                });
        }
        return ranked.sort((a, b) => {
            if (a.score !== b.score)
                return b.score - a.score;
            const ai = idOf(a.app), bi = idOf(b.app);
            if (category === 'Recent')
                return recents.indexOf(ai) - recents.indexOf(bi);
            const af = favorites.indexOf(ai), bf = favorites.indexOf(bi);
            if (af >= 0 || bf >= 0) {
                if (af < 0)
                    return 1;
                if (bf < 0)
                    return -1;
                if (af !== bf)
                    return af - bf;
            }
            return a.app.name.localeCompare(b.app.name);
        }).map(row => row.app);
    }
    signal launchSucceeded(string appId)
    signal launchFailed(string appId, string message)
    function launch(entry) {
        if (!entry || launching)
            return false;
        const id = idOf(entry);
        error = '';
        launching = true;
        Settings.execute(id === 'nothing-studio' ? ['studio','open'] : ['launch', id], (okay, data, message) => {
            error = okay ? '' : message;
            launching = false;
            if (okay)
                launchSucceeded(id);
            else
                launchFailed(id, error);
        });
        return true;
    }
}
