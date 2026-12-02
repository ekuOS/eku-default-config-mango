import sys
from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gtk, GtkLayerShell


def close_on_escape(window, event):
    if event.keyval != Gdk.KEY_Escape:
        return False
    window.destroy()
    return True


def configure_layer(window, name):
    window.set_name(name)
    window.set_decorated(False)
    window.set_app_paintable(True)
    window.set_visual(window.get_screen().get_rgba_visual())
    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_namespace(window, name)
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)


def toggle_calendar(app):
    windows = app.get_windows()
    if windows:
        windows[0].destroy()
        return

    window = Gtk.ApplicationWindow(application=app, title="カレンダー")
    configure_layer(window, "mango-calendar")
    window.set_resizable(False)
    GtkLayerShell.set_anchor(window, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_margin(window, GtkLayerShell.Edge.TOP, 8)
    GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.EXCLUSIVE)
    window.connect("key-press-event", close_on_escape)

    backdrop = Gtk.Window()
    configure_layer(backdrop, "mango-calendar-dismiss")
    for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.RIGHT,
                 GtkLayerShell.Edge.BOTTOM, GtkLayerShell.Edge.LEFT):
        GtkLayerShell.set_anchor(backdrop, edge, True)
    GtkLayerShell.set_exclusive_zone(backdrop, -1)
    GtkLayerShell.set_keyboard_mode(backdrop, GtkLayerShell.KeyboardMode.NONE)
    backdrop.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)

    def close_on_outside_click(_backdrop, _event):
        window.destroy()
        return True

    backdrop.connect("button-press-event", close_on_outside_click)
    window.connect("destroy", lambda _window: backdrop.destroy())

    style = Gtk.CssProvider()
    style.load_from_path(str(Path(__file__).with_name("calendar.css")))
    Gtk.StyleContext.add_provider_for_screen(
        window.get_screen(), style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )

    calendar = Gtk.Calendar()
    calendar.set_size_request(300, 220)
    window.add(calendar)
    backdrop.show()
    window.show_all()


app = Gtk.Application(application_id="org.ekuos.MangoCalendar")
app.connect("activate", toggle_calendar)
sys.exit(app.run(sys.argv))
