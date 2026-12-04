#!/usr/bin/env bash
set -euo pipefail

pictures_dir=${XDG_PICTURES_DIR:-$(xdg-user-dir PICTURES 2>/dev/null || printf '%s' "$HOME/Pictures")}
out_dir="$pictures_dir/Screenshots"
mkdir -p -- "$out_dir"

grim -t ppm - | satty --filename - --fullscreen --initial-tool crop \
    --output-filename "$out_dir/$(date +%F-%H%M%S-%N).png" \
    --copy-command 'wl-copy --type image/png' --save-after-copy --early-exit all
