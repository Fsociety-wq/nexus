.pragma library
// Keep the active numeric workspace visible, including 6–10 on compact panels.
function workspaceIds(activeId,count) {
    count=Math.max(1,Math.min(10,Math.floor(count)));
    const active=Math.max(1,Math.min(10,Number(activeId) || 1));
    const start=Math.max(1,Math.min(11-count,active-Math.floor(count/2)));
    const result=[];
    for(let i=0;i<count;i++)result.push(start+i);
    return result;
}
function timePattern(format) {return format==='12h' ? 'hh:mm AP' : 'hh:mm';}
function panelTimePattern(format,showDate,compact) {
    return (showDate && !compact ? 'ddd  d MMM  ·  ' : '')+timePattern(format);
}
