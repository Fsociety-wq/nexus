// Original C boundary; Qt types remain inside the system Qt/LayerShellQt ABI.
#include <LayerShellQt/Window>
#include <QWindow>
#include <QScreen>
extern "C" int seasonal_layer_attach(void *window, void *screen) {
    auto *w = static_cast<QWindow *>(window);
    if (!w) return 0;
    auto *layer = LayerShellQt::Window::get(w);
    if (!layer) return 0;
    layer->setScope(QStringLiteral("seasonal-effects"));
    layer->setLayer(LayerShellQt::Window::LayerTop);
    layer->setAnchors(LayerShellQt::Window::Anchors(LayerShellQt::Window::AnchorTop) | LayerShellQt::Window::AnchorBottom |
                      LayerShellQt::Window::AnchorLeft | LayerShellQt::Window::AnchorRight);
    layer->setExclusiveZone(-1);
    layer->setKeyboardInteractivity(LayerShellQt::Window::KeyboardInteractivityNone);
    layer->setActivateOnShow(false);
    layer->setScreen(static_cast<QScreen *>(screen));
    return 1;
}
extern "C" int seasonal_layer_property(void *window, int field) {
    auto *layer = LayerShellQt::Window::get(static_cast<QWindow *>(window));
    if (!layer) return -99;
    if (field == 0) return layer->keyboardInteractivity();
    if (field == 1) return layer->exclusionZone();
    if (field == 2) return layer->layer();
    return layer->anchors();
}
