#!/bin/bash
# Colinha de atalhos (Super+F1): mostra num menu com busca todos os atalhos
# que têm { description = "..." } no hyprland.lua. Digite pra filtrar, Esc fecha.
pidof -x fuzzel >/dev/null && { pkill -x fuzzel; exit 0; }
hyprctl binds -j | python3 ~/.config/hypr/scripts/atalhos.py \
  | fuzzel --dmenu --prompt "  atalhos: " --width 60 --lines 15 >/dev/null
