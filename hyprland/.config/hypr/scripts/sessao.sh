#!/bin/bash
# Separa o visual das sessões. Chamado no login:
#   sessao.sh hyprland   (conf/autostart.lua)        gtk.css Catppuccin
#   sessao.sh gnome      (sessao-gnome.service)      sem gtk.css (Adwaita) e dconf normal
C="$HOME/.config"
for v in 3.0 4.0; do
    css="$C/gtk-$v/gtk.css"
    # só mexe em symlink (ou onde não há nada): nunca apaga um arquivo de verdade
    if [ -e "$css" ] && [ ! -L "$css" ]; then continue; fi
    case "$1" in
        hyprland) ln -sfn "../../dotfiles/gtk/.config/gtk-$v/gtk.css" "$css" ;;
        gnome)    rm -f "$css" ;;
    esac
done
# se o Hyprland travou, a variável sobra no systemd (linger) e o GNOME abriria com o banco errado
[ "$1" = gnome ] && systemctl --user unset-environment DCONF_PROFILE HYPRLAND_INSTANCE_SIGNATURE
exit 0
