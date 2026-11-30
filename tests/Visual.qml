import QtQuick
import Quickshell
import QtTest
import "../modules"
import "../components"
import "../services"
import "../themes"

ShellRoot {
    FloatingWindow {
        id: window
        visible: true
        implicitWidth: 700
        implicitHeight: 740
        AppIcon { id: known; desktopId: 'org.kde.dolphin.desktop' }
        AppIcon { id: unknown; desktopId: 'org.example.unfamiliar.desktop'; x: 50 }
        DotClock { id: clock; text: '12:59 PM'; y: 55 }
        Item { id: card; width: 20; height: 20 }
        RevealMotion { id: motion; surface: card }
        TestCase { id: input; name: 'DesignInput'; when: false; optional: true }
        ShortcutGuide { width: 640; height: 600; visible: false }
        DesignLab { id: lab; width: 640; height: 680; visible: false }
        property int concealedCount: 0
        property string savedId: ''
        Connections { target: motion; function onConcealed() { window.concealedCount++; } }
        Timer {
            running: true
            repeat: true
            interval: 40
            property int stage: 0
            property int tries: 0
            function check(value, message) {
                if (!value) { console.error('VISUAL_FAIL ' + message); Qt.exit(1); }
            }
            onTriggered: {
                if (!Settings.loaded || Settings.pending) { if (++tries > 100) { check(false, 'settings timeout'); } return; }
                if (stage === 0) {
                    check(known.symbol === 'folder', 'known app classification');
                    check(unknown.symbol === '', 'unknown preserves its own icon');
                    Settings.setValue('reducedMotion', false);
                    Settings.setValue('animations', 'enhanced');
                } else if (stage === 1) {
                    motion.shown = true;
                    check(motion.running, 'reveal starts');
                    Settings.setValue('reducedMotion', true);
                } else if (stage === 2) {
                    check(!motion.running && card.scale === 1 && card.opacity === 1, 'reduce motion settles running transition');
                    motion.shown = false;
                    motion.shown = true;
                    check(!motion.running, 'reduce motion prevents reveal');
                    Settings.setValue('theme', 'light');
                    clock.text = '01:00 AM';
                } else if (stage === 3) {
                    check(!Theme.dark, 'light theme');
                    check(clock.available, 'clock render context');
                    lab.visible = true;
                    lab.promptField.text = 'темна, блакитний, панель знизу, оригінальні іконки';
                    lab.inspect();
                } else if (stage === 4) {
                    check(lab.proposal !== null && lab.proposal.changes.panelPosition === 'bottom', 'design preview');
                    check(Settings.values.theme === 'light', 'preview does not apply');
                    input.mouseClick(input.findChild(lab, 'nothing-design-apply'));
                } else if (stage === 5) {
                    check(Settings.values.theme === 'dark' && Settings.values.panelPosition === 'bottom', 'apply from UI');
                    check(known.symbol === '', 'original app icon mode');
                    Settings.execute(['design', 'undo']);
                } else if (stage === 6) {
                    check(Settings.values.theme === 'light' && Settings.values.panelPosition === 'top', 'design undo');
                    Settings.setValue('reducedMotion', false);
                    Settings.setValue('animations', 'balanced');
                } else if (stage === 7) {
                    motion.shown = false;
                    check(motion.running, 'exit transition starts');
                } else if (stage === 8) {
                    if (motion.running) return;
                    check(card.opacity === 0 && window.concealedCount > 0, 'exit finishes hidden');
                    motion.shown = true;
                } else if (stage === 9) {
                    motion.shown = false;
                    motion.shown = true;
                } else if (stage === 10) {
                    if (motion.running) return;
                    check(card.opacity === 1 && card.scale === 1, 'rapid reopen settles');
                    lab.browsePresets();
                } else if (stage === 11) {
                    check(lab.galleryItem !== null && lab.catalog.length >= 24, 'gallery loads full catalog');
                    lab.galleryItem.category = 'light';
                    check(lab.galleryItem.results.length > 0 && lab.galleryItem.results.every(item => item.settings.theme === 'light'), 'light filter');
                    lab.galleryItem.category = 'calm';
                    check(lab.galleryItem.results.every(item => item.settings.reducedMotion), 'calm filter');
                    lab.galleryItem.category = 'all';
                    const field = input.findChild(lab.galleryItem, 'nothing-preset-search');
                    field.text = 'Game Focus';
                    check(lab.galleryItem.results.length === 1, 'preset search');
                    field.forceActiveFocus();
                    input.keyClick(Qt.Key_Return);
                } else if (stage === 12) {
                    check(!lab.browsing && lab.proposal !== null, 'keyboard opens recipe preview');
                    check(lab.proposal.changes.showDesktopClock === false, 'game recipe preview');
                    check(Settings.values.theme === 'light' && Settings.values.showDesktopClock, 'gallery did not auto apply');
                    lab.tweaking = true;
                    lab.adjust('accent','#ffc39d');
                } else if (stage === 13) {
                    check(lab.proposal.changes.accent === '#ffc39d', 'manual accent preview');
                    const combo=input.findChild(lab,'tweak-theme');
                    combo.forceActiveFocus();input.keyClick(Qt.Key_End);
                } else if (stage === 14) {
                    check(lab.proposal.changes.theme === 'light', 'manual theme via keyboard');
                    check(Settings.values.showDesktopClock, 'manual preview did not apply');
                    input.mouseClick(input.findChild(lab,'nothing-save-style'));
                } else if (stage === 15) {
                    input.findChild(lab,'nothing-style-name').text='Visual <draft>';
                    input.findChild(lab,'nothing-save-dialog').accept();
                } else if (stage === 16) {
                    check(lab.catalog.length === 25, 'saved style appended');
                    check(Settings.values.showDesktopClock, 'saving did not apply');
                    lab.browsePresets();
                } else if (stage === 17) {
                    lab.galleryItem.category='mine';
                    check(lab.galleryItem.results.length === 1, 'personal gallery filter');
                    const field=input.findChild(lab.galleryItem,'nothing-preset-search');
                    field.forceActiveFocus();input.keyClick(Qt.Key_Return);
                } else if (stage === 18) {
                    check(!lab.browsing && lab.proposal.changes.accent === '#ffc39d', 'saved style opens real preview');
                    window.savedId=lab.catalog.find(item => item.personal === true).id;
                    lab.browsePresets();
                } else if (stage === 19) {
                    lab.galleryItem.category='mine';
                } else if (stage === 20) {
                    input.mouseClick(input.findChild(lab.galleryItem,'remove-'+window.savedId));
                    check(lab.browsing, 'delete button does not select preset');
                } else if (stage === 21) {
                    input.findChild(lab.galleryItem,'nothing-remove-style-dialog').reject();
                    check(lab.catalog.length === 25, 'cancel deletion preserves style');
                    input.mouseClick(input.findChild(lab.galleryItem,'remove-'+window.savedId));
                } else if (stage === 22) {
                    input.findChild(lab.galleryItem,'nothing-remove-style-dialog').accept();
                } else {
                    check(lab.catalog.length === 24, 'saved style removed without changing appearance');
                    check(Settings.values.showDesktopClock, 'deleting did not apply');
                    console.log('VISUAL_PASS'); Qt.quit();
                }
                ++stage;
            }
        }
    }
}
