"""Notify running KDE/Qt applications about appearance changes."""
import sys
from PySide6.QtCore import QCoreApplication
from PySide6.QtDBus import QDBusConnection, QDBusMessage


def main():
    app = QCoreApplication(sys.argv)
    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        print('Сесія D-Bus недоступна; може знадобитися повторний запуск програм.')
        return 1
    if '--icons' in sys.argv:
        message = QDBusMessage.createSignal('/KIconLoader', 'org.kde.KIconLoader', 'iconChanged')
        message.setArguments([0])
    elif '--fonts' in sys.argv:
        message = QDBusMessage.createSignal('/KDEPlatformTheme', 'org.kde.KDEPlatformTheme', 'refreshFonts')
    elif '--palette' in sys.argv:
        message = QDBusMessage.createSignal('/KGlobalSettings', 'org.kde.KGlobalSettings', 'notifyChange')
        message.setArguments([0, 0])
    else:
        return 2
    return 0 if bus.send(message) else 1


if __name__ == '__main__':
    sys.exit(main())
