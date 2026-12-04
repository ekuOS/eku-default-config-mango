# eku-default-config-mango

Default configuration for the ekuOS MangoWM session. The repository mirrors the
installed filesystem:

- `etc/mango/config.conf` – MangoWM defaults: Waybar and swaync autostart,
  blur for the Celer launcher, and key bindings.
- `etc/xdg/eku/waybar/` – Waybar layout and style started by the MangoWM
  configuration.
- `etc/xdg/gtklock/style.css` – gtklock lock-screen style.
- `etc/xdg/xdg-desktop-portal-wlr/mango` – uses
  `sway-screen-share-picker` to choose a screen-sharing source.

Users can override each file in `~/.config`. Civilight packages every file
except those listed in `.civilightignore`.
