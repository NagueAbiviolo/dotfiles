#!/bin/bash
# Instala o Hyprland ao lado do GNOME (não remove nada do GNOME/CRD).
# Rodar: pkexec ./setup/hyprland/instalar.sh
set -e
dnf -y copr enable sdegler/hyprland
dnf -y install hyprland hyprlock hypridle hyprpaper hyprpolkitagent xdg-desktop-portal-hyprland \
  waybar fuzzel mako cliphist grim slurp pavucontrol network-manager-applet blueman
echo
echo "Pronto. Saia da sessão e escolha 'Hyprland' na engrenagem do GDM."
