#!/bin/bash
# Liga/desliga a luz noturna na hora (o horário automático fica em ~/.config/hypr/hyprsunset.conf)
pgrep -x hyprsunset >/dev/null || { setsid -f hyprsunset >/dev/null 2>&1; sleep 0.5; }
estado="$XDG_RUNTIME_DIR/luz-noturna-ligada"
if [ -e "$estado" ]; then
    hyprctl hyprsunset identity >/dev/null && rm -f "$estado"
    notify-send -t 2000 "Luz noturna" "Desligada"
else
    hyprctl hyprsunset temperature 4000 >/dev/null && touch "$estado"
    notify-send -t 2000 "Luz noturna" "Ligada (4000K)"
fi
