import QtQuick
import "../themes"

// Original 3×5 digit grid; repaints only on time, size or palette changes.
Canvas {
    id: clock
    property string text: '00:00'
    property color ink: Theme.text
    readonly property var digits: ({
        '0': ['111','101','101','101','111'], '1': ['010','110','010','010','111'],
        '2': ['111','001','111','100','111'], '3': ['111','001','111','001','111'],
        '4': ['101','101','111','001','001'], '5': ['111','100','111','001','111'],
        '6': ['111','100','111','101','111'], '7': ['111','001','010','010','010'],
        '8': ['111','101','111','101','111'], '9': ['111','101','111','001','111'],
        ':': ['0','1','0','1','0']
    })
    implicitWidth: 310
    implicitHeight: 86
    Accessible.role: Accessible.StaticText
    Accessible.name: text
    onTextChanged: requestPaint()
    onInkChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    Text {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        text: clock.text.split(' ').slice(1).join(' ')
        color: clock.ink
        font.family: Theme.mono
        font.pixelSize: 12
    }
    onPaint: {
        const ctx = getContext('2d');
        ctx.reset();
        const value = text.split(' ')[0];
        let columns = 0;
        for (const ch of value) columns += (digits[ch]?.[0].length || 3) + 1;
        const step = Math.min((width - (text.indexOf(' ') >= 0 ? 38 : 0)) / Math.max(1, columns - 1), height / 5);
        ctx.fillStyle = ink;
        let x = 0;
        for (const ch of value) {
            const rows = digits[ch];
            if (rows) for (let y = 0; y < 5; ++y)
                for (let col = 0; col < rows[y].length; ++col)
                    if (rows[y][col] === '1') {
                        ctx.beginPath();
                        ctx.arc((x + col + .5) * step, (y + .5) * step, step * .32, 0, Math.PI * 2);
                        ctx.fill();
                    }
            x += (rows?.[0].length || 3) + 1;
        }
    }
}
