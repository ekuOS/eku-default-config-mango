# eku-default-config-mango

System defaults for the ekuOS MangoWM session. Civilight installs the files at
their matching paths under `/etc` and `/usr`.

- `/etc/mango/config.conf` sets the layout, shortcuts, compositor effects and
  session startup. Display scaling follows MangoWM's defaults.
- `/etc/xdg/eku/waybar/` supplies the bar theme and modules. The session discovers
  connected displays and builds the workspace strip for each one.
- `/etc/xdg/eku/swaync/` supplies the notification center, audio and power
  controls. The session generates device, IPv4 and uptime data under
  `XDG_RUNTIME_DIR`.
- `/etc/xdg/eku/soteria/style.css` supplies the Polkit prompt theme. The
  Mango session starts Soteria through a user service and uses
  `lxqt-policykit-agent` if Soteria is unavailable.
- `/etc/xdg/gtklock/` supplies the lock screen layout and style.
  `/usr/share/backgrounds/eku-mango/` contains the wallpaper and its blurred
  lock-screen variant.
- `/etc/xdg/foot/` supplies the terminal profile. The MangoWM shortcuts apply
  terminal translucency and open a floating Foot window with Super+Shift+Enter.
- `/etc/xdg/eku/fcitx5/profile` seeds the Japanese keyboard and Mozc profile
  when the user has no Fcitx5 profile.
- `/etc/xdg/xdg-desktop-portal-wlr/mango` selects the packaged
  `sway-screen-share-picker` for screen sharing.

The session expects Waybar with Mango modules, SwayNotificationCenter with
widget toggles, Foot, Celer, gtklock, swaybg, swayidle and Fcitx5 with Mozc.
Install `soteria` in the system path or in `~/.local/bin` to use the GTK
Polkit prompt.
The calendar and power dialogs use Python 3, PyGObject, GTK 3 and GTK Layer
Shell. The audio controls use PipeWire and `pactl`. Screenshots use grim,
Satty and wl-clipboard.

To customize the session, place a MangoWM config under
`${XDG_CONFIG_HOME:-$HOME/.config}/mango/`. The supplied startup commands also
look for `mango/waybar.jsonc`, `mango/waybar.css`, `swaync/config.json` and
`swaync/style.css` there. gtklock accepts a user config in `gtklock/config.ini`.
The Soteria launcher copies the theme to `soteria/style.css` when you first
start it. Edit that file to customize the prompt.
Place `wallpaper.jpg` in your Pictures directory to choose a desktop wallpaper.
