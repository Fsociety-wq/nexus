pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Networking
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower

Singleton {
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var microphone: Pipewire.defaultAudioSource
    readonly property bool audioReady: sink !== null && sink.ready && sink.audio !== null
    readonly property bool muted: audioReady ? sink.audio.muted : false
    readonly property real volume: audioReady ? sink.audio.volume : 0
    readonly property var battery: UPower.displayDevice
    readonly property bool hasBattery: battery !== null && battery.ready && battery.isPresent && battery.isLaptopBattery
    readonly property int batteryPercent: hasBattery ? Math.round(battery.percentage * 100) : 0
    readonly property string network: Networking.backend === NetworkBackendType.None ? 'Мережа недоступна' : Networking.connectivity === NetworkConnectivity.Full ? 'Підключено' : Networking.connectivity === NetworkConnectivity.Portal ? 'Потрібен вхід у мережу' : Networking.connectivity === NetworkConnectivity.Limited ? 'Локальна мережа' : 'Немає підключення'
    readonly property string connection: Networking.devices.values.filter(d => d.connected).map(d => d.name).join(', ')
    PwObjectTracker {
        objects: [Pipewire.defaultAudioSink, Pipewire.defaultAudioSource]
    }
    function setVolume(value) {
        if (audioReady)
            sink.audio.volume = Math.max(0, Math.min(1, value));
    }
    function toggleMute() {
        if (audioReady)
            sink.audio.muted = !sink.audio.muted;
    }
}
