.pragma library

function validMonth(year, month) {
    return Number.isInteger(year) && year >= 1900 && year <= 2200 && Number.isInteger(month) && month >= 0 && month < 12;
}
function key(date) {
    return date.getFullYear() + '-' + String(date.getMonth()+1).padStart(2,'0') + '-' + String(date.getDate()).padStart(2,'0');
}
function cells(year, month) {
    if (!validMonth(year,month)) return [];
    const first=new Date(year,month,1,12);
    const offset=(first.getDay()+6)%7;
    const result=[];
    for (let i=0;i<42;i++) {
        const date=new Date(year,month,1-offset+i,12);
        result.push({date:date,key:key(date),day:date.getDate(),inMonth:date.getMonth()===month});
    }
    return result;
}
function shifted(date, days) {
    return new Date(date.getFullYear(),date.getMonth(),date.getDate()+days,12);
}
