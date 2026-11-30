.pragma library
// Window titles are transient data. Nothing here executes queries or stores history.
function fold(value) { return String(value || '').slice(0,4096).normalize('NFKC').toLocaleLowerCase(); }
function parse(query) {
    const text=String(query || '').slice(0,512).trim();
    const match=/^@([1-9][0-9]{0,2})(?:\s+|$)/.exec(text);
    return {workspace:match ? Number(match[1]) : null,tokens:fold(match ? text.slice(match[0].length) : text).split(/\s+/).filter(Boolean)};
}
function results(windows,query,currentOnly,activeWorkspace) {
    const search=parse(query);
    const scope=search.workspace !== null ? search.workspace : currentOnly ? activeWorkspace : null;
    return windows.filter(window => {
        if (!window || !window.wayland) return false;
        if (scope !== null && window.workspace?.id !== scope) return false;
        const text=fold(window.title)+' '+fold(window.wayland.appId);
        return search.tokens.every(token => text.indexOf(token)>=0);
    }).sort((a,b) => Number(b.activated)-Number(a.activated) || Number(b.urgent)-Number(a.urgent)
        || (a.workspace?.id ?? 0)-(b.workspace?.id ?? 0) || fold(a.title).localeCompare(fold(b.title)));
}
