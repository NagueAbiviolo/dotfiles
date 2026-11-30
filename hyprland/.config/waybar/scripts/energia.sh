#!/bin/bash
# Menu de energia (botão ⏻ da waybar e Super+Shift+M).
# Tela própria em ~/.config/hypr/scripts/energia/energia.py; chamar de novo fecha.
# Se ela não abrir (erro), cai no menu simples do fuzzel. Menu antigo: ~/.config/tema/energia.sh.antes
PY="$HOME/.config/hypr/scripts/energia/energia.py"
pkill -f "python3 $PY" && exit 0
LD_PRELOAD=/usr/lib64/libgtk4-layer-shell.so.0 python3 "$PY" 2>>"$HOME/.cache/energia.log"
st=$?
# 0 = fechou normal; >128 = fechado por sinal (apertou o atalho de novo). Só erro de verdade cai no fuzzel.
(( st == 0 || st > 128 )) && exit 0

escolha=$(printf "  Bloquear\n󰍃  Sair do Hyprland\n  Reiniciar\n⏻  Desligar\n" | fuzzel --dmenu --prompt "  " --lines 4 --width 22)
case "$escolha" in
    *Bloquear*)  hyprlock ;;
    *Sair*)      hyprctl dispatch 'hl.dsp.exit()' ;;
    *Reiniciar*) systemctl reboot ;;
    *Desligar*)  systemctl poweroff ;;
esac
