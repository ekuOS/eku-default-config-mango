import json
import os
import shlex
import subprocess
from pathlib import Path


DEFAULTS = Path("/etc/xdg/eku/waybar")
USER_CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "mango"


def main():
    config = USER_CONFIG / "waybar.jsonc"
    style = USER_CONFIG / "waybar.css"
    command = ["waybar", "-s", str(style if style.is_file() else DEFAULTS / "style.css")]
    if config.is_file():
        os.execvp("waybar", [*command, "-c", str(config)])

    template = (DEFAULTS / "config.jsonc").read_text()
    config = Path(os.environ["XDG_RUNTIME_DIR"]) / "eku-mango-waybar.json"
    previous_outputs = None
    bar = None
    with subprocess.Popen(["mmsg", "watch", "all-monitors"], stdout=subprocess.PIPE, text=True) as monitors:
        try:
            for line in monitors.stdout:
                state = json.loads(line)
                outputs = sorted(monitor["name"] for monitor in state["monitors"])
                if outputs == previous_outputs:
                    continue
                previous_outputs = outputs
                if bar is not None and bar.poll() is None:
                    bar.terminate()
                    bar.wait()
                if outputs:
                    settings = []
                    for output in outputs:
                        command_argument = json.dumps(shlex.quote(output))[1:-1]
                        output_config = json.loads(template.replace("@OUTPUT@", command_argument))
                        output_config["output"] = output
                        settings.append(output_config)
                    config.write_text(json.dumps(settings))
                    bar = subprocess.Popen([*command, "-c", str(config)])
        finally:
            if bar is not None and bar.poll() is None:
                bar.terminate()
                bar.wait()
            monitors.terminate()


if __name__ == "__main__":
    main()
