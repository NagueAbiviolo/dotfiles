#!/bin/bash
# Super+W: escolhe um papel de parede de ~/Imagens/Wallpapers e aplica com transição (swww).
# Cada orientação de monitor tem o seu (o HDMI é vertical, o Gigabyte horizontal):
#   wallpaper.sh                           abre o seletor (wallpapers/seletor.py)
#   wallpaper.sh [--onde O] ARQUIVO        aplica; O = horizontal | vertical | ambos (padrão: ambos)
#   wallpaper.sh --restaurar               reaplica os últimos (usado no login)
# Escolhidos: ~/.cache/wallpaper-atual (horizontal) e ~/.cache/wallpaper-atual-vertical (links).
# O hyprlock usa os dois.
CACHE="$HOME/.cache"
LINK_H="$CACHE/wallpaper-atual"
LINK_V="$CACHE/wallpaper-atual-vertical"

link_de() { [ "$1" = vertical ] && echo "$LINK_V" || echo "$LINK_H"; }

# saídas (DP-2,HDMI-A-1...) de uma orientação; vertical = monitor girado 90/270°
saidas_de() {
    hyprctl monitors -j | python3 -c '
import json, sys
o = sys.argv[1]
print(",".join(m["name"] for m in json.load(sys.stdin)
               if (m["transform"] % 2 == 1 or m["height"] > m["width"]) == (o == "vertical")))' "$1"
}

aplicar() { # $1 = arquivo, $2 = orientação, $3.. = opções extras do swww
    local arq="$1" ori="$2"; shift 2
    [ -f "$arq" ] || { notify-send "Papel de parede" "Arquivo não encontrado: $arq"; exit 1; }
    pgrep -x swww-daemon >/dev/null || { swww-daemon & sleep 0.5; }
    ln -sfn "$arq" "$(link_de "$ori")"
    local saidas; saidas=$(saidas_de "$ori")
    [ -n "$saidas" ] && swww img -o "$saidas" "$arq" --transition-fps 144 "$@"
}

case "$1" in
    --restaurar)
        h=$(readlink -f "$LINK_H"); v=$(readlink -f "$LINK_V")
        [ -f "$v" ] || v="$h"   # ainda sem vertical escolhido: usa o mesmo
        [ -f "$h" ] && aplicar "$h" horizontal --transition-type none
        [ -f "$v" ] && aplicar "$v" vertical --transition-type none
        ;;
    "")
        # seletor com filtros; Super+W de novo fecha
        pkill -f "wallpapers/seletor.py" && exit 0
        exec python3 ~/.config/hypr/scripts/wallpapers/seletor.py ;;
    *)
        onde=ambos
        if [ "$1" = --onde ]; then onde="$2"; shift 2; fi
        arq=$(readlink -f "$1")
        efeito=(--transition-type wipe --transition-angle 30 --transition-duration 1.2)
        case "$onde" in
            horizontal|vertical) aplicar "$arq" "$onde" "${efeito[@]}" ;;
            *) aplicar "$arq" horizontal "${efeito[@]}" & aplicar "$arq" vertical "${efeito[@]}"; wait ;;
        esac ;;
esac
