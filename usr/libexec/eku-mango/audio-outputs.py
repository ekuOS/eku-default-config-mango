import json
import fcntl
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from pathlib import Path


DIRECTORY = Path(os.environ["XDG_RUNTIME_DIR"]) / "eku-mango-swaync"
CONFIG = DIRECTORY / "config.json"
STYLE = DIRECTORY / "audio-output.css"
SCRIPT = Path(__file__).resolve()
CONTROL_CENTER = "org.erikreider.swaync.cc"
RUNTIME = Path(os.environ["XDG_RUNTIME_DIR"])
STATE = RUNTIME / "swaync-audio-output-expanded"
LOCK = RUNTIME / "swaync-audio-output.lock"


def pactl(*args):
    return subprocess.check_output(
        ["pactl", *args], encoding="utf-8", errors="replace", timeout=3,
        env={**os.environ, "LC_ALL": "C"}, stderr=subprocess.DEVNULL,
    ).strip()


def output_devices():
    devices = {}
    for sink in json.loads(pactl("--format=json", "list", "sinks")):
        props = sink.get("properties", {})
        candidates = (
            props.get("node.nick"), props.get("device.description"),
            sink.get("description"), sink["name"],
        )
        name = next(text for text in candidates if text and text != "(null)")
        devices[sink["name"]] = name
    return devices


def select_command(device):
    return shlex.join(["python3", str(SCRIPT), "select", device])


def write_file(path, contents):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False,
    ) as file:
        file.write(contents)
    staged = Path(file.name)
    try:
        staged.chmod(path.stat().st_mode & 0o777)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def refresh(allow_rebuild):
    with LOCK.open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        refresh_locked(allow_rebuild)


def refresh_locked(allow_rebuild):
    devices = output_devices()
    content = CONFIG.read_text(encoding="utf-8")
    match = re.search(r'"buttons-grid#audio-outputs"\s*:\s*\{[^{}]*?"actions"\s*:\s*\[', content)
    if match is None:
        return
    start = match.end() - 1
    actions, length = json.JSONDecoder().raw_decode(content[start:])
    labels = Counter(devices.values())
    rows = [
        {
            "label": name if labels[name] == 1 else f"{name} ({device})",
            "command": select_command(device),
        }
        for device, name in sorted(devices.items(), key=lambda item: (item[1].casefold(), item[0]))
    ] or [{"label": "No output devices"}]

    if allow_rebuild and actions != rows:
        records = ",\n".join("        " + json.dumps(row, ensure_ascii=False) for row in rows)
        write_file(CONFIG, content[:start] + "[\n" + records + "\n      ]" + content[start + length:])
        subprocess.run(["swaync-client", "-R", "-sw"], check=True, timeout=4)
        actions = rows

    default = select_command(pactl("get-default-sink")) if devices else ""
    index = next((i for i, row in enumerate(actions, 1) if row.get("command") == default), None)
    css = "/* Audio output picker state, generated from PipeWire. */\n"
    if STATE.exists():
        css += """.control-center {
  --audio-heading-bottom-radius: 0px;
  --audio-list-padding: 4px;
  --audio-row-margin: 1px;
  --audio-row-padding: 5px;
  --audio-row-height: 24px;
  --audio-row-font: 13px;
  --audio-row-opacity: 1;
}
"""
        if index is not None:
            css += f""".widget-buttons-grid.audio-outputs flowboxchild:nth-child({index}) > button {{
  background-image: -gtk-icontheme("object-select-symbolic");
  background-color: rgba(255, 255, 255, 0.10);
}}
"""
    if STYLE.read_text(encoding="utf-8") != css:
        write_file(STYLE, css)
        subprocess.run(["swaync-client", "-rs", "-sw"], check=True, timeout=4)


def watch():
    from gi.repository import Gio, GLib

    loop = GLib.MainLoop()
    proxy = Gio.DBusProxy.new_for_bus_sync(
        Gio.BusType.SESSION, Gio.DBusProxyFlags.DO_NOT_LOAD_PROPERTIES, None,
        CONTROL_CENTER, "/org/erikreider/swaync/cc", CONTROL_CENTER, None,
    )
    previous_visibility = None
    pending = 0

    def refresh_now():
        nonlocal pending
        pending = 0
        try:
            visible = proxy.call_sync("GetVisibility", None, Gio.DBusCallFlags.NONE, 1000).unpack()[0]
            if not visible:
                STATE.unlink(missing_ok=True)
            refresh(allow_rebuild=not visible)
        except (GLib.Error, subprocess.SubprocessError) as error:
            print(f"Audio output refresh: {error}", file=sys.stderr)
        return GLib.SOURCE_REMOVE

    def schedule_refresh():
        nonlocal pending
        if pending == 0:
            pending = GLib.timeout_add(150, refresh_now)
        return GLib.SOURCE_REMOVE

    def on_center_change(_proxy, _sender, signal, arguments):
        nonlocal previous_visibility
        if signal == "SubscribeV2":
            visible = arguments.unpack()[2]
            if visible != previous_visibility:
                previous_visibility = visible
                if not visible:
                    STATE.unlink(missing_ok=True)
                schedule_refresh()

    def read_audio_events():
        for line in events.stdout:
            if re.search(r" on (sink|server) #", line):
                GLib.idle_add(schedule_refresh)
        GLib.idle_add(loop.quit)

    proxy.connect("g-signal", on_center_change)
    proxy.connect("notify::g-name-owner", lambda *_args: schedule_refresh())
    with subprocess.Popen(
        ["pactl", "subscribe"], stdout=subprocess.PIPE, text=True,
        env={**os.environ, "LC_ALL": "C"},
    ) as events:
        threading.Thread(target=read_audio_events, daemon=True).start()
        schedule_refresh()
        loop.run()
    return 1


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["watch"]:
            sys.exit(watch())
        case ["refresh"]:
            refresh(allow_rebuild=True)
        case ["select", device]:
            if not STATE.exists():
                sys.exit(0)
            if device not in output_devices():
                sys.exit("Audio output is no longer available")
            pactl("set-default-sink", device)
        case ["toggle"]:
            if os.environ.get("SWAYNC_TOGGLE_STATE") == "true":
                STATE.touch()
            else:
                STATE.unlink(missing_ok=True)
            refresh(allow_rebuild=False)
        case _:
            sys.exit("Usage: audio-outputs.py watch | refresh | toggle | select DEVICE")
