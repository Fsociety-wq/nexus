import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Item {
    id: root
    signal closeRequested
    signal pageRequested(string page)
    property var entries:[]
    property var proposal:null
    property string chosen:''
    property string chosenName:''
    property string message:''
    property bool browsing:false
    readonly property var preview:Object.assign({},Settings.values,proposal?.changes || {})
    readonly property var featured:entries.filter(p=>['signal','paper','quiet','sakura','mono-dark','glacier'].indexOf(p.id)>=0)
    function choose(id) {
        if (Settings.pending) return;
        const item=entries.find(p=>p.id===id);if (!item)return;
        Settings.execute(['design','plan',(item.personal?'saved:':'preset:')+id],(okay,data,error)=>{
            if(okay){proposal=data.proposal;chosen=id;chosenName=item.name;message='Перегляд · зміни ще не застосовані.';browsing=false;}
            else message='Не вдалося відкрити стиль. '+error;
        });
    }
    function apply() {
        if (!proposal || Settings.pending)return;
        Settings.execute(['design','apply',JSON.stringify(proposal)],(okay,data,error)=>{
            if(okay){proposal=null;message='Готово. Оформлення застосовано.';}
            else message='Не вдалося застосувати стиль. '+error;
        });
    }
    Component.onCompleted:Settings.execute(['design','presets'],(okay,data,error)=>{if(okay){entries=data.presets;message=data.warning || '';}else message=error;})
    Loader {
        anchors.fill:parent;active:root.browsing
        sourceComponent:PresetGallery {entries:root.entries;onPresetPicked:id=>root.choose(id);onRemovalRequested:id=>Settings.execute(['design','remove',id],(okay,data,error)=>{if(okay)root.entries=data.presets;else root.message=error;});onCloseRequested:root.browsing=false}
    }
    ColumnLayout {
        visible:!root.browsing;anchors.fill:parent;spacing:12
        RowLayout {
            Heading {text:'Оформлення';Layout.fillWidth:true}
            NButton {glyph:'close';Accessible.name:'Закрити оформлення';onClicked:root.closeRequested()}
        }
        Caption {text:'Обери вигляд, переглянь його й натисни «Застосувати».';Layout.fillWidth:true}
        ScrollView {
            id: scroller
            Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:availableWidth;clip:true
            ColumnLayout {
                width:scroller.availableWidth;spacing:12
                StylePreview {objectName:'nothing-appearance-preview';values:root.preview;Layout.fillWidth:true;Layout.preferredHeight:210}
                Caption {text:root.proposal?'Перегляд: '+root.chosenName:'Поточне оформлення';Layout.fillWidth:true}
                GridLayout {
                    columns:width<420?2:3;Layout.fillWidth:true
                    Repeater {
                        model:root.featured
                        NButton {required property var modelData;objectName:'appearance-'+modelData.id;text:modelData.name;implicitHeight:44;Layout.fillWidth:true;selected:root.chosen===modelData.id;enabled:!Settings.pending;onClicked:root.choose(modelData.id)}
                    }
                }
                NButton {text:'Усі стилі · '+root.entries.length;enabled:root.entries.length>0;onClicked:root.browsing=true}
                Caption {text:'Шпалери й додаткові віджети збережуться.';Layout.fillWidth:true}
                NButton {text:'Налаштувати деталі…';onClicked:root.pageRequested('style-editor')}
            }
        }
        Caption {text:root.message;visible:text!=='';Layout.fillWidth:true;color:Theme.accent;maximumLineCount:3;elide:Text.ElideRight}
        RowLayout {
            Layout.fillWidth:true
            NButton {objectName:'nothing-appearance-apply';text:'Застосувати';selected:true;enabled:!Settings.pending && !!root.proposal && root.proposal.diff.length>0;Layout.fillWidth:true;onClicked:root.apply()}
            NButton {objectName:'nothing-appearance-undo';text:'Повернути як було';visible:Settings.appearanceUndoAvailable;enabled:!Settings.pending;onClicked:Settings.execute(['design','undo'],(okay,data,error)=>{root.proposal=null;root.chosen='';root.message=okay?'Попереднє оформлення повернуто.':error;})}
        }
    }
}
