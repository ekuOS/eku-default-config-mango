import argparse
import subprocess
import sys
from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gtk, GtkLayerShell


ACTIONS = {
    "suspend": (
        "Suspend", "Suspend this computer?",
        "You can resume your session when you wake it.",
        ("systemctl", "suspend"),
    ),
    "logout": (
        "Log Out", "Log out of this session?",
        "Open applications will close.",
        ("mmsg", "dispatch", "quit"),
    ),
    "reboot": (
        "Restart", "Restart this computer?",
        "Open applications will close.",
        ("systemctl", "reboot"),
    ),
    "poweroff": (
        "Power Off", "Power off this computer?",
        "Open applications will close.",
        ("systemctl", "poweroff"),
    ),
}


def show_confirmation(app, action):
    if app.get_windows():
        return

    label, question, explanation, command = ACTIONS[action]
    subprocess.run(["swaync-client", "-cp", "-sw"], check=False)
    window = Gtk.ApplicationWindow(application=app, title=label)
    window.set_name("mango-power-confirmation")
    window.set_decorated(False)
    window.set_resizable(False)
    window.set_app_paintable(True)
    screen = window.get_screen()
    window.set_visual(screen.get_rgba_visual())

    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_namespace(window, "mango-power-confirmation")
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.EXCLUSIVE)

    style = Gtk.CssProvider()
    style.load_from_path(str(Path(__file__).with_suffix(".css")))
    Gtk.StyleContext.add_provider_for_screen(screen, style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def close_on_escape(_window, event):
        if event.keyval == Gdk.KEY_Escape:
            window.destroy()
            return True
        return False

    def confirm(_button):
        subprocess.Popen(command, start_new_session=True)
        window.destroy()

    window.connect("key-press-event", close_on_escape)
    dialog = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    dialog.get_style_context().add_class("confirmation")
    window.add(dialog)

    heading = Gtk.Label(label=question, xalign=0)
    heading.get_style_context().add_class("heading")
    dialog.pack_start(heading, False, False, 0)
    description = Gtk.Label(label=explanation, xalign=0, wrap=True, max_width_chars=40)
    description.get_style_context().add_class("description")
    dialog.pack_start(description, False, False, 0)

    actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.END)
    dialog.pack_start(actions, False, False, 0)
    cancel = Gtk.Button(label="Cancel", can_default=True)
    cancel.connect("clicked", lambda _button: window.destroy())
    actions.pack_start(cancel, False, False, 0)
    confirm_button = Gtk.Button(label=label)
    confirm_button.get_style_context().add_class("confirm")
    confirm_button.connect("clicked", confirm)
    actions.pack_start(confirm_button, False, False, 0)
    window.set_default(cancel)
    window.set_focus(cancel)
    window.show_all()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Confirm a MangoWM power action.")
    parser.add_argument("action", choices=ACTIONS)
    args = parser.parse_args()
    app = Gtk.Application(application_id="org.ekuos.MangoPowerConfirmation")
    app.connect("activate", show_confirmation, args.action)
    sys.exit(app.run([sys.argv[0]]))
