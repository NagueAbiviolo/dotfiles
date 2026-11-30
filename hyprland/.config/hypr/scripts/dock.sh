#!/bin/bash
# Dock no Gigabyte (aparece ao encostar o mouse no meio da borda de baixo). Super+D liga/desliga.
#   dock.sh           (re)inicia (usado no autostart e pelo tema.sh)
#   dock.sh --toggle  fecha se estiver aberto, senão abre
# Se o dock fechar sozinho, é reaberto (até 5 vezes seguidas). Log: ~/.cache/nwg-dock.log
LOG="$HOME/.cache/nwg-dock.log"

parar() { pkill -f "dock.sh --vigiar"; pkill -f "bin/nwg-dock-hyprland"; }

case "$1" in
    --toggle)
        if pgrep -f "bin/nwg-dock-hyprland" >/dev/null; then parar; exit 0; fi ;;
    --vigiar)
        falhas=0
        while [ $falhas -lt 5 ]; do
            # a porta do Gigabyte muda (DP-1/DP-2): acha o nome pela descrição
            saida=$(hyprctl monitors -j | jq -r '.[] | select(.description | startswith("GIGA-BYTE")) | .name' | head -1)
            inicio=$(date +%s)
            # caminho completo: o PATH do Hyprland não inclui ~/.local/bin
            "$HOME/.local/bin/nwg-dock-hyprland" -d -hd 150 -i 40 -mb 8 -p bottom -l top ${saida:+-o "$saida"} -nolauncher >>"$LOG" 2>&1
            st=$?
            echo "$(date '+%F %T') dock saiu (código $st)" >>"$LOG"
            # durou mais de 1 min = não é erro em loop, zera a contagem
            [ $(( $(date +%s) - inicio )) -gt 60 ] && falhas=0 || falhas=$((falhas + 1))
            sleep 1
        done
        exit 0 ;;
esac

parar; sleep 0.3
tail -n 200 "$LOG" > "$LOG.tmp" 2>/dev/null && mv "$LOG.tmp" "$LOG"   # log não cresce pra sempre
setsid -f "$0" --vigiar >/dev/null 2>&1
