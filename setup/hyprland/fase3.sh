#!/bin/bash
# Fase 3 do ricing: papel de parede animado, central de notificações, luz noturna.
# Rodar: pkexec ./setup/hyprland/fase3.sh
set -e
dnf -y install swww SwayNotificationCenter hyprsunset
echo
echo "Pronto. Avise o Claude que terminou."
