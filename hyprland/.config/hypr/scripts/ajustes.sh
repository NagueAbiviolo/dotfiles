#!/bin/bash
# Super+A: menu de ajustes rápidos. Mostra o estado de cada coisa e alterna a escolhida.
# Modo jogo/blur/gaps/animações ficam em conf/modos.lua (chamados via hyprctl eval).
pidof -x fuzzel >/dev/null && { pkill -x fuzzel; exit 0; }

ESTADO="$XDG_RUNTIME_DIR/hypr-modos"
estado() { grep -q "^$1=1" "$ESTADO" 2>/dev/null; }
marca() { if "$@"; then echo "󰔡 "; else echo "󰨙 "; fi; }

luz()  { [ -e "$XDG_RUNTIME_DIR/luz-noturna-ligada" ]; }
dnd()  { [ "$(swaync-client -D 2>/dev/null)" = "true" ]; }

menu=$(cat <<EOF
$(marca estado jogo)  Modo jogo
$(marca luz)  Luz noturna
$(marca dnd)  Não perturbe
$(marca estado blur)  Blur
$(marca estado gaps)  Gaps
$(marca estado anim)  Animações
󰏘   Cor de destaque ($(cat ~/.config/tema/destaque 2>/dev/null))
EOF
)

escolha=$(echo "$menu" | fuzzel --dmenu --prompt "  ajustes: " --lines 7 --width 30)
case "$escolha" in
    *"Modo jogo"*)    hyprctl eval 'modos.jogo()' >/dev/null ;;
    *"Luz noturna"*)  ~/.config/hypr/scripts/luz-noturna.sh ;;
    *"Não perturbe"*) [ "$(swaync-client -d)" = "true" ] && n="Ligado" || n="Desligado"
                      [ "$n" = "Desligado" ] && notify-send -t 2000 "Não perturbe" "$n" ;;
    *Blur*)           hyprctl eval 'modos.blur()' >/dev/null ;;
    *Gaps*)           hyprctl eval 'modos.gaps()' >/dev/null ;;
    *"Animações"*)    hyprctl eval 'modos.anim()' >/dev/null ;;
    *destaque*)       ~/.config/hypr/scripts/tema.sh ;;
esac
