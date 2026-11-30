.pragma library
function parse(line) {
    if (typeof line!=='string' || line.length>80) return null;
    const fields=line.trim().replace(/;$/,'').split(';');
    if (fields.length!==8 || fields.some(s=>!/^\d{1,3}$/.test(s))) return null;
    const values=fields.map(s=>Number(s));
    return values.some(n=>n>100) ? null : values.map(n=>n/100);
}
