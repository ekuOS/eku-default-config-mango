#!/usr/bin/env bash
set -eu

style_directory="${XDG_RUNTIME_DIR:?}/eku-mango-swaync"
style_changed=false

write_style_asset() {
    local path="$style_directory/$1" data=$2 staged
    if [[ ! -r $path || $(< "$path") != "$data" ]]; then
        staged=$(mktemp "${path}.XXXXXXXX")
        printf '%s\n' "$data" > "$staged"
        mv -f -- "$staged" "$path"
        style_changed=true
    fi
}

reload_style() {
    if $style_changed; then
        swaync-client -rs -sw >/dev/null || :
        style_changed=false
    fi
}

refresh_network_tile() {
    local link name address wifi_present=false wifi_ip= ethernet_ip=
    local icon text addresses default_link
    addresses=$(ip -4 -o addr show scope global)
    default_link=$(ip -4 -o route show default | awk 'NR == 1 { for (i = 1; i < NF; i++) if ($i == "dev") { print $(i + 1); break } }')
    for link in /sys/class/net/*; do
        name=${link##*/}
        address=$(awk -v name="$name" '$2 == name { split($4, address, "/"); print address[1]; exit }' <<< "$addresses")
        if [[ -d $link/wireless || -L $link/phy80211 ]]; then
            wifi_present=true
            if [[ -n $address && ( -z $wifi_ip || $name == "$default_link" ) ]]; then
                wifi_ip=$address
            fi
        elif [[ -e $link/device && $(< "$link/type") == 1 && -n $address && ( -z $ethernet_ip || $name == "$default_link" ) ]]; then
            ethernet_ip=$address
        fi
    done

    if $wifi_present; then
        icon=network-wireless-connected-symbolic
        text=${wifi_ip:-No IPv4}
    else
        icon=network-wired-symbolic
        text=${ethernet_ip:-No IPv4}
    fi

    # GTK's CSS image loader rasterizes at the SVG's intrinsic size.
    local svg='<svg xmlns="http://www.w3.org/2000/svg" width="244" height="38" viewBox="0 0 122 19">
  <text x="61" y="14" text-anchor="middle" font-family="Noto Sans CJK JP, sans-serif" font-size="12" font-weight="600" fill="#fafafa">'$text'</text>
</svg>'
    local css=".widget-buttons-grid.quick-settings {
  --network-tile-icon: -gtk-icontheme(\"$icon\");
}"
    write_style_asset quick-network-ip-2x.svg "$svg"
    write_style_asset quick-network.css "$css"
}

refresh_uptime() {
    local seconds=$1 minutes days hours text
    minutes=$(( seconds / 60 ))
    days=$(( minutes / 1440 ))
    hours=$(( minutes / 60 % 24 ))
    printf -v text '%dh %02dm %02ds' "$hours" "$(( minutes % 60 ))" "$(( seconds % 60 ))"
    if (( days > 0 )); then
        text="${days}d $text"
    fi
    # GTK caches CSS images by URL, so a new second needs a new filename.
    local graphic="uptime-status-$seconds.svg"
    write_style_asset "$graphic" '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="60" viewBox="0 0 200 30">
  <text x="0" y="19" font-family="Noto Sans CJK JP, sans-serif" font-size="13" fill="#e5e5e5">Uptime <tspan dx="5" font-weight="600">'"$text"'</tspan></text>
</svg>'
    write_style_asset uptime-status.css ".widget-menubar.power {
  --uptime-status-image: url(\"$graphic\");
}"
}

prune_uptime_images() {
    local minimum=$(( $1 - 2 )) path seconds
    for path in "$style_directory"/uptime-status-[0-9]*.svg; do
        [[ -f $path ]] || continue
        seconds=${path##*/uptime-status-}
        seconds=${seconds%.svg}
        if [[ $seconds =~ ^[0-9]+$ ]] && (( 10#$seconds < minimum || 10#$seconds > $1 )); then
            unlink -- "$path"
        fi
    done
}

watch_uptime() {
    local elapsed seconds previous= remaining delay
    while [[ $(busctl --user call org.erikreider.swaync.cc /org/erikreider/swaync/cc org.erikreider.swaync.cc GetVisibility) == 'b true' ]]; do
        read -r elapsed _ </proc/uptime
        seconds=${elapsed%.*}
        if [[ $seconds != "$previous" ]]; then
            refresh_uptime "$seconds"
            reload_style
            prune_uptime_images "$seconds"
            previous=$seconds
        fi

        # Align checks to 500ms boundaries after reloading CSS.
        read -r elapsed _ </proc/uptime
        remaining=$(( 50 - 10#${elapsed#*.} % 50 ))
        printf -v delay '0.%02d' "$remaining"
        sleep "$delay"
    done
}

case ${1:-} in
    init) refresh_network_tile ;;
    status)
        refresh_network_tile
        reload_style
        flock -w 0.75 "$XDG_RUNTIME_DIR/swaync-uptime.lock" bash "${BASH_SOURCE[0]}" watch-uptime </dev/null >/dev/null 2>&1 &
        if LC_ALL=C timeout 3 bluetoothctl show | awk '$1 == "Powered:" && $2 == "yes" { on = 1 } END { exit !on }'; then
            echo true
        else
            echo false
        fi
        ;;
    watch-uptime) watch_uptime ;;
    bluetooth-set)
        case ${SWAYNC_TOGGLE_STATE:-} in
            true) power=on ;;
            false) power=off ;;
            *) exit 2 ;;
        esac
        if ! timeout 4 bluetoothctl power "$power" >/dev/null; then
            notify-send 'Bluetooth' "Could not turn Bluetooth $power."
        fi
        ;;
    dnd-set)
        case ${SWAYNC_TOGGLE_STATE:-} in
            true) swaync-client -dn -sw ;;
            false) swaync-client -df -sw ;;
            *) exit 2 ;;
        esac
        ;;
    *) exit 2 ;;
esac
