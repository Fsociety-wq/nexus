import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../services"
import "../themes"

ScrollView {
    id: root
    property bool showHeader: true
    property var controller: Media.controller
    signal closeRequested
    clip:true;contentWidth:availableWidth
    palette.highlight:Theme.accent;palette.button:Theme.hover;palette.text:Theme.text;palette.buttonText:Theme.text;palette.base:Theme.background
    ColumnLayout {
        width:root.availableWidth;spacing:12
        RowLayout {
            visible:root.showHeader;Layout.fillWidth:true
            Heading { text:'Музика';Layout.fillWidth:true }
            NButton { glyph:'close';Accessible.name:'Закрити музику';onClicked:root.closeRequested() }
        }
        ComboBox {
            id: selector;objectName:'nothing-media-selector';Layout.fillWidth:true
            model:root.controller.players;textRole:'identity'
            currentIndex:root.controller.players.indexOf(root.controller.active)
            enabled:count>0
            onActivated:index=>{const p=root.controller.players[index];if(p)root.controller.select(p.dbusName);}
            Accessible.name:'Обрати програвач'
        }
        NButton { text:'Автоматично обирати активний';selected:root.controller.selectedName==='';enabled:root.controller.players.length>0;onClicked:root.controller.select('') }
        MediaCard { id: card;objectName:'nothing-media-card';controller:root.controller;Layout.fillWidth:true;Layout.preferredHeight:360 }
        RowLayout {
            Layout.fillWidth:true
            Caption { text:'Гучність програвача' }
            Slider {
                objectName:'nothing-media-volume';Layout.fillWidth:true
                from:0;to:1;stepSize:.05;value:root.controller.active?.volume || 0
                enabled:!!root.controller.active && root.controller.active.canControl && root.controller.active.volumeSupported
                Accessible.name:'Гучність обраного програвача'
                onMoved:root.controller.volume(value,root.controller.active)
            }
        }
        CheckBox { text:'Плеєр на робочому столі';checked:Settings.values.showMediaWidget;onToggled:Settings.setValue('showMediaWidget',checked);palette.windowText:Theme.text }
        Caption { Layout.fillWidth:true;text:'Підтримка дій залежить від програвача. Назви треків не записуються в історію; обкладинки з мережі не завантажуються.' }
    }
}
