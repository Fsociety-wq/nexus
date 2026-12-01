import QtQuick

QtObject {
    id:root
    property var backend:null
    property var nodes:[]
    readonly property bool available:!!backend && backend.ready
    readonly property var outputs:nodes.filter(n=>n && n.audio && !n.isStream && n.isSink)
    readonly property var inputs:nodes.filter(n=>n && n.audio && !n.isStream && !n.isSink)
    readonly property var streams:nodes.filter(n=>n && n.audio && n.isStream && !n.isSink)
    readonly property var sink:available?backend.defaultAudioSink:null
    readonly property var source:available?backend.defaultAudioSource:null
    property var pending:null
    property string pendingKind:''
    property string message:''
    readonly property bool busy:pending!==null
    function usable(node){return available && !!node && nodes.indexOf(node)>=0 && node.ready && !!node.audio;}
    function label(node){
        if(!node)return 'Пристрій недоступний';
        const app=node.ready && node.isStream?node.properties?.['application.name']:'';
        return String(app || node.description || node.nickname || node.name || 'Аудіопристрій').slice(0,160);
    }
    function prefer(node,kind){
        const choices=kind==='sink'?outputs:kind==='source'?inputs:[];
        if(busy || !usable(node) || choices.indexOf(node)<0){message='Пристрій ще не готовий або вже недоступний.';return false;}
        pending=node;pendingKind=kind;message='Перемикаємо пристрій…';deadline.restart();
        if(kind==='sink')backend.preferredDefaultAudioSink=node;else backend.preferredDefaultAudioSource=node;
        reconcile();return true;
    }
    function volume(node,value){
        if(!usable(node) || !Number.isFinite(value))return false;
        node.audio.volume=Math.max(0,Math.min(1,value));return true;
    }
    function mute(node){
        if(!usable(node))return false;
        node.audio.muted=!node.audio.muted;return true;
    }
    function reconcile(){
        if(!pending)return;
        if(!available || nodes.indexOf(pending)<0){pending=null;deadline.stop();message='Пристрій від’єднано або аудіосервер недоступний.';return;}
        if((pendingKind==='sink'?sink:source)===pending){pending=null;deadline.stop();message='Пристрій перемкнено.';}
    }
    onNodesChanged:reconcile()
    onAvailableChanged:reconcile()
    onSinkChanged:reconcile()
    onSourceChanged:reconcile()
    function expire(){pending=null;deadline.stop();message='Аудіосервер не підтвердив перемикання. Перевір підключення та стан PipeWire/WirePlumber.';}
    property Timer deadline:Timer {interval:6000;onTriggered:root.expire()}
}
