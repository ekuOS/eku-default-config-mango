import json
import os
import socket
import subprocess
import sys


def messages(command):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.connect(os.environ["MANGO_INSTANCE_SIGNATURE"])
        client.sendall(f"{command}\n".encode())
        with client.makefile(encoding="utf-8") as stream:
            for line in stream:
                yield json.loads(line)


def visible_tags(state):
    occupied = [
        tag["index"] for tag in state["tags"]
        if tag["is_active"] or tag["is_urgent"] or tag["client_count"] > 0
    ]
    if not occupied or state["active_tags"] == [0]:
        return range(0)
    return range(min(occupied), max(occupied) + 1)


def watch(output, number):
    previous = None
    for state in messages(f"watch tags {output}"):
        label = ""
        style = ""
        if number in visible_tags(state):
            tag = next(tag for tag in state["tags"] if tag["index"] == number)
            label = str(number)
            if tag["is_urgent"]:
                style = "urgent"
            elif tag["is_active"]:
                style = "active"
        current = {"text": label, "class": style}
        if current != previous:
            print(json.dumps(current), flush=True)
            previous = current


def scroll(output, direction):
    state = json.loads(subprocess.check_output(["mmsg", "get", "tags", output], timeout=3))
    tags = visible_tags(state)
    active_tags = state["active_tags"]
    if active_tags and active_tags[0] in tags:
        offset = (tags.index(active_tags[0]) + direction) % len(tags)
        select(output, tags[offset])


def select(output, number):
    subprocess.run(["mmsg", "dispatch", f"focusmon,{output}"], check=True)
    subprocess.run(["mmsg", "dispatch", f"view,{number}"], check=True)


if __name__ == "__main__":
    output, action, *args = sys.argv[1:]
    if action == "watch":
        watch(output, int(args[0]))
    elif action == "select":
        select(output, int(args[0]))
    else:
        scroll(output, {"previous": -1, "next": 1}[action])
