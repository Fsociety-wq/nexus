.pragma library
// Pure search scoring. Query text is data and is never evaluated or executed.
function fold(value) {
    return String(value || '').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase().trim();
}
function score(entry,query) {
    const needle=fold(query);
    if(!needle)return 0;
    const name=fold(entry.name),generic=fold(entry.genericName);
    const keywords=fold((entry.keywords || []).join(' ')),comment=fold(entry.comment);
    const words=name.split(/\s+/);
    let total=name===needle ? 500 : name.startsWith(needle) ? 250 : 0;
    for(const token of needle.split(/\s+/)) {
        if(name.startsWith(token))total+=90;
        else if(words.some(word=>word.startsWith(token)))total+=60;
        else if(name.indexOf(token)>=0)total+=40;
        else if(generic.indexOf(token)>=0 || keywords.indexOf(token)>=0)total+=25;
        else if(comment.indexOf(token)>=0)total+=10;
        else return -1;
    }
    return total;
}
