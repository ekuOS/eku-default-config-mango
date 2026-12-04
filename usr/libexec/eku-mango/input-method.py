import json

from gi.repository import Gio, GLib


WATCHER = "org.kde.StatusNotifierWatcher"
WATCHER_PATH = "/StatusNotifierWatcher"
ITEM = "org.kde.StatusNotifierItem"
MOZC_LABELS = {
    "fcitx_mozc_hiragana": "あ",
    "fcitx_mozc_katakana_full": "ア",
    "fcitx_mozc_katakana_half": "ｱ",
    "fcitx_mozc_alpha_full": "Ａ",
}


def property_value(bus, address, interface, name):
    try:
        reply = bus.call_sync(
            *address, "org.freedesktop.DBus.Properties", "Get",
            GLib.Variant("(ss)", (interface, name)), None,
            Gio.DBusCallFlags.NONE, 750, None,
        )
        return reply.unpack()[0]
    except GLib.Error:
        return None


def main():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    item = None
    last_label = None

    def publish():
        nonlocal last_label
        icon = property_value(bus, item, ITEM, "IconName") if item else None
        if icon:
            label = MOZC_LABELS.get(icon.removeprefix("org.fcitx.Fcitx5."), "A")
        else:
            try:
                reply = bus.call_sync(
                    "org.fcitx.Fcitx5", "/controller", "org.fcitx.Fcitx.Controller1",
                    "CurrentInputMethod", None, None, Gio.DBusCallFlags.NONE, 750, None,
                )
                label = "あ" if reply.unpack()[0] == "mozc" else "A"
            except GLib.Error:
                label = ""
        if label != last_label:
            print(json.dumps({"text": label}, ensure_ascii=False), flush=True)
            last_label = label

    def discover(*_args):
        nonlocal item
        item = None
        entries = property_value(bus, (WATCHER, WATCHER_PATH), WATCHER, "RegisteredStatusNotifierItems")
        for entry in entries or ():
            service, _, path = entry.partition("/")
            address = (service, f"/{path}" if path else "/StatusNotifierItem")
            if property_value(bus, address, ITEM, "Id") == "Fcitx":
                item = address
                break
        publish()

    def icon_changed(_bus, sender, path, *_args):
        if (sender, path) == item:
            publish()

    for signal in ("StatusNotifierItemRegistered", "StatusNotifierItemUnregistered"):
        bus.signal_subscribe(WATCHER, WATCHER, signal, WATCHER_PATH, None,
                             Gio.DBusSignalFlags.NONE, discover)
    bus.signal_subscribe(None, ITEM, "NewIcon", None, None, Gio.DBusSignalFlags.NONE, icon_changed)
    Gio.bus_watch_name_on_connection(bus, WATCHER, Gio.BusNameWatcherFlags.NONE, discover, discover)
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
