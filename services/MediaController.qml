import QtQuick

QtObject {
    id: root
    property var players: []
    property string selectedName: ''
    readonly property var active: players.find(p=>p.dbusName===selectedName) || players.find(p=>p.isPlaying) || players[0] || null
    function available(player) {return !!player && players.indexOf(player)>=0;}
    function select(name) {
        if (name!=='' && !players.some(p=>p.dbusName===name)) return false;
        selectedName=name;return true;
    }
    function perform(action,expected) {
        const p=active;
        if (!available(p) || expected && expected!==p || !p.canControl) return false;
        if (action==='toggle' && p.canTogglePlaying) p.togglePlaying();
        else if (action==='next' && p.canGoNext) p.next();
        else if (action==='previous' && p.canGoPrevious) p.previous();
        else if (action==='shuffle' && p.shuffleSupported) p.shuffle=!p.shuffle;
        else return false;
        return true;
    }
    function seek(seconds,expected,track) {
        const p=active;
        if (!available(p) || p!==expected || p.uniqueId!==track || !p.canControl || !p.canSeek || !p.positionSupported || !p.lengthSupported || !Number.isFinite(seconds) || !Number.isFinite(p.length) || p.length<=0) return false;
        p.position=Math.max(0,Math.min(p.length,seconds));return true;
    }
    function volume(value,expected) {
        const p=active;
        if (!available(p) || p!==expected || !p.canControl || !p.volumeSupported || !Number.isFinite(value)) return false;
        p.volume=Math.max(0,Math.min(1,value));return true;
    }
}
