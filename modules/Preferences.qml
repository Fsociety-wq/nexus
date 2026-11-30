import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../services"
import "../themes"
import "../components"

Item {
    id: root
    signal pageRequested(string page)
    signal closeRequested
    ColumnLayout {
        anchors.fill:parent;spacing:16
        RowLayout {
            Heading {text:'Налаштування';Layout.fillWidth:true}
            NButton {glyph:'close';Accessible.name:'Закрити налаштування';onClicked:root.closeRequested()}
        }
        Caption {text:'Почни з готового оформлення. Решта — за бажанням.';Layout.fillWidth:true}
        ScrollView {
            id: scroller;objectName:'nothing-preferences-scroll'
            Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:availableWidth;clip:true;rightPadding:10
            ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
            ScrollBar.vertical:NScrollBar {objectName:'nothing-options-scrollbar';parent:scroller;x:scroller.width-width;y:0;height:scroller.height}
            ColumnLayout {
                width:scroller.availableWidth;spacing:10
                SettingsLink {objectName:'nothing-settings-appearance';text:'Оформлення';description:'Готові стилі, перегляд і повернення змін';glyph:'sun';Layout.fillWidth:true;onClicked:root.pageRequested('design')}
                SettingsLink {text:'Шпалери';description:'Обрати своє зображення для робочого столу';glyph:'image';Layout.fillWidth:true;onClicked:root.pageRequested('wallpapers')}
                SettingsLink {text:'Віджети й ефекти';description:'Музика, годинник, світло та фокус';glyph:'grid';Layout.fillWidth:true;onClicked:root.pageRequested('calendar')}
                SettingsLink {text:'Звук і підключення';description:'Гучність, Wi-Fi та Bluetooth';glyph:'volume';Layout.fillWidth:true;onClicked:root.pageRequested('status')}
                SettingsLink {text:'Екран і введення';description:'Масштаб, розкладки клавіатури й тачпад';glyph:'fullscreen';Layout.fillWidth:true;onClicked:root.pageRequested('devices')}
                SettingsLink {text:'Допомога з керуванням';description:'Пошук сполучень клавіш';glyph:'document';Layout.fillWidth:true;onClicked:root.pageRequested('shortcuts')}
                NButton {objectName:'nothing-preferences-advanced';text:'Додаткові параметри…';Layout.fillWidth:true;onClicked:root.pageRequested('advanced')}
                Caption {text:'Nothing Shell '+Settings.releaseVersion+' · рання версія';Layout.fillWidth:true}
                Caption {visible:Settings.error!=='';text:Settings.error;Layout.fillWidth:true;color:Theme.accent}
            }
        }
    }
}
