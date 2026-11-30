import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Item {
    id:root
    signal closeRequested
    property string tab:'display'
    property bool available:false
    property var monitors:[]
    property var inputValues:({keyboardLayout:'us,ua',keyboardSwitch:'alt_shift',pointerSpeed:0,naturalScroll:true,tapToClick:true})
    property var draft:Object.assign({},inputValues)
    property string message:''
    property string token:''
    property string phase:''
    property double expires:0
    property int remaining:0
    property bool polling:false
    property var lifetime:({alive:true})
    readonly property var monitor:monitors[monitorChoice.currentIndex] || null
    readonly property bool previewing:phase==='pending' || phase==='confirming' || phase==='reverting'
    readonly property bool dirty:JSON.stringify(draft)!==JSON.stringify(inputValues)
    Component.onDestruction:lifetime.alive=false
    function request(args,callback){const guard=lifetime;Settings.execute(['devices'].concat(args),(okay,data,error)=>{if(guard.alive)callback(okay,data.devices || {},error);});}
    function load(){request(['get'],(okay,data,error)=>{if(okay){available=!!data.available;monitors=data.monitors || [];inputValues=data.input;draft=Object.assign({},data.input);message=data.message || '';}else message=error;});}
    function modeIndex(m){
        if(!m)return -1;
        let best=0,difference=Infinity;
        for(let i=0;i<m.modes.length;i++){const parts=m.modes[i].split('@'),size=parts[0].split('x');if(Number(size[0])===m.width && Number(size[1])===m.height){const delta=Math.abs(parseFloat(parts[1])-m.refresh);if(delta<difference){difference=delta;best=i;}}}
        return best;
    }
    function scaleIndex(value){const values=[.75,1,1.25,1.5,1.75,2,2.5,3];let best=1;for(let i=0;i<values.length;i++)if(Math.abs(values[i]-value)<Math.abs(values[best]-value))best=i;return best;}
    function patch(key,value){const next=Object.assign({},draft);next[key]=value;draft=next;}
    function preview(){if(!monitor)return;request(['preview',JSON.stringify({name:monitor.name,mode:monitor.modes[modeChoice.currentIndex],scale:[.75,1,1.25,1.5,1.75,2,2.5,3][scaleChoice.currentIndex]})],(okay,data,error)=>{if(okay){token=data.token;phase=data.phase;expires=data.expires;remaining=15;message='Бачиш зображення? Натисни «Залишити», інакше попередній режим повернеться.';}else message=error;});}
    function decide(action){request([action,token],(okay,data,error)=>{if(okay)phase=data.phase;else message=error;});}
    Component.onCompleted:load()
    Timer {
        interval:1000;repeat:true;running:root.previewing
        onTriggered:{
            root.remaining=Math.max(0,Math.ceil(root.expires-Date.now()/1000));
            if(Date.now()/1000>root.expires+10){root.phase='unknown';root.message='Не вдалося отримати остаточний стан. Перевір зображення й онови список екранів.';return;}
            if(root.polling)return;root.polling=true;
            root.request(['status',root.token],(okay,data,error)=>{root.polling=false;if(okay){root.phase=data.phase;if(data.phase==='kept')root.message='Режим залишено до кінця цього сеансу.';if(data.phase==='reverted')root.message='Попередній режим повернуто.';if(data.phase==='failed')root.message=data.message;}else root.message=error;});
        }
    }
    ColumnLayout {
        anchors.fill:parent;spacing:14
        RowLayout {Heading {text:'Екран і введення';Layout.fillWidth:true} NButton {glyph:'close';Accessible.name:'Закрити екран і введення';onClicked:root.closeRequested()}}
        RowLayout {NButton {text:'Екран';selected:root.tab==='display';onClicked:root.tab='display'} NButton {text:'Клавіатура й тачпад';selected:root.tab==='input';onClicked:root.tab='input'}}
        ScrollView {
            id:scroll;Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:availableWidth;clip:true
            palette.highlight:Theme.accent;palette.text:Theme.text;palette.button:Theme.hover;palette.buttonText:Theme.text;palette.base:Theme.background
            ColumnLayout {
                width:scroll.availableWidth;spacing:14
                ColumnLayout {
                    visible:root.tab==='display';Layout.fillWidth:true;spacing:12
                    Caption {text:'Обери режим і перевір його протягом 15 секунд. Перший варіант підтримує один звичайний SDR-екран.';Layout.fillWidth:true}
                    ComboBox {id:monitorChoice;Layout.fillWidth:true;model:root.monitors;textRole:'label';enabled:!root.previewing;Accessible.name:'Екран'}
                    Caption {text:root.monitor?root.monitor.width+' × '+root.monitor.height+' · '+Math.round(root.monitor.refresh)+' Гц · '+Math.round(root.monitor.scale*100)+'%':'Екранів не знайдено';Layout.fillWidth:true}
                    Caption {text:'Роздільність і частота'}
                    ComboBox {id:modeChoice;Layout.fillWidth:true;model:root.monitor?.modes || [];currentIndex:root.modeIndex(root.monitor);enabled:!!root.monitor && root.monitor.editable && !root.previewing;Accessible.name:'Роздільність і частота'}
                    Caption {text:'Масштаб інтерфейсу'}
                    ComboBox {id:scaleChoice;Layout.fillWidth:true;model:['75%','100%','125%','150%','175%','200%','250%','300%'];currentIndex:root.monitor?root.scaleIndex(root.monitor.scale):1;enabled:!!root.monitor && root.monitor.editable && !root.previewing;Accessible.name:'Масштаб екрана'}
                    Caption {visible:!!root.monitor && !root.monitor.editable;text:'Ця конфігурація поки доступна лише для перегляду. Кілька екранів, HDR, поворот і дзеркалювання ще не редагуються.';Layout.fillWidth:true}
                    NButton {objectName:'nothing-display-preview';text:'Перевірити режим';selected:true;enabled:root.available && !!root.monitor && root.monitor.editable && modeChoice.currentIndex>=0 && !root.previewing && !Settings.pending;onClicked:root.preview()}
                    RowLayout {
                        visible:root.previewing
                        NButton {objectName:'nothing-display-keep';text:'Залишити · '+root.remaining+' с';enabled:root.phase==='pending' && root.remaining>0 && !Settings.pending;onClicked:root.decide('keep')}
                        NButton {text:'Повернути';enabled:root.phase==='pending' && !Settings.pending;onClicked:root.decide('revert')}
                    }
                    Caption {text:'Зміна екрана діє до виходу із сеансу. Підтвердження не зберігає її на наступний вхід. Повернення працює окремим процесом, навіть якщо закрити цю панель.';Layout.fillWidth:true}
                }
                ColumnLayout {
                    visible:root.tab==='input';Layout.fillWidth:true;spacing:12
                    Caption {text:'Розкладки клавіатури'}
                    ComboBox {objectName:'nothing-input-layout';Layout.fillWidth:true;model:['English + Українська','English','Українська','English + British','English + Deutsch','English + Polski'];currentIndex:['us,ua','us','ua','us,gb','us,de','us,pl'].indexOf(root.draft.keyboardLayout);onActivated:index=>root.patch('keyboardLayout',['us,ua','us','ua','us,gb','us,de','us,pl'][index]);Accessible.name:'Розкладки клавіатури'}
                    Caption {text:'Перемикання розкладок'}
                    ComboBox {Layout.fillWidth:true;model:['Alt + Shift','Ctrl + Shift','Caps Lock'];currentIndex:['alt_shift','ctrl_shift','caps'].indexOf(root.draft.keyboardSwitch);onActivated:index=>root.patch('keyboardSwitch',['alt_shift','ctrl_shift','caps'][index]);Accessible.name:'Перемикання розкладок'}
                    Caption {text:'Швидкість вказівника · '+root.draft.pointerSpeed}
                    Slider {Layout.fillWidth:true;from:-100;to:100;stepSize:5;value:root.draft.pointerSpeed;onMoved:root.patch('pointerSpeed',Math.round(value));Accessible.name:'Швидкість вказівника'}
                    CheckBox {text:'Природна прокрутка тачпада';checked:root.draft.naturalScroll;onToggled:root.patch('naturalScroll',checked);palette.windowText:Theme.text}
                    CheckBox {text:'Натискання дотиком до тачпада';checked:root.draft.tapToClick;onToggled:root.patch('tapToClick',checked);palette.windowText:Theme.text}
                    NButton {objectName:'nothing-input-apply';text:'Застосувати введення';selected:true;enabled:root.available && root.dirty && !Settings.pending && !root.previewing;onClicked:root.request(['input',JSON.stringify(root.draft)],(okay,data,error)=>{if(okay){root.inputValues=data.input;root.draft=Object.assign({},data.input);root.message='Готово. Параметри введення збережено для наступних сеансів.';}else root.message=error;})}
                    Caption {text:'Зміни зберігаються лише для Nothing Shell. Super + Space залишається кнопкою запуску програм.';Layout.fillWidth:true}
                }
            }
        }
        Caption {text:root.message;visible:text!=='';maximumLineCount:4;elide:Text.ElideRight;Layout.fillWidth:true}
        NButton {text:'Оновити список екранів';enabled:!Settings.pending && !root.previewing;onClicked:root.load()}
    }
}
