#!/bin/bash
# Fase 3 do ricing: papel de parede animado, central de notificações, luz noturna.
# Rodar: pkexec ./setup/hyprland/fase3.sh
set -e
dnf -y install swww SwayNotificationCenter hyprsunset
# O pacote do Fedora 45 traz um swaync.service de usuário que duplica o exec-once do
# Hyprland (o segundo sai com "already running" e fica como falha): desliga o serviço.
systemctl --global mask swaync.service
echo
echo "Pronto. Saia e entre de novo no Hyprland."
