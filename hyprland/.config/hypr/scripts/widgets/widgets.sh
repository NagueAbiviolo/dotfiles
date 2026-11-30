#!/bin/bash
# Widgets no monitor em pé. Super+Shift+W alterna: completo → mínimo → desligado → completo.
#   widgets.sh           (re)inicia (autostart), no último modo usado (padrão: mínimo)
#   widgets.sh --toggle  passa pro próximo modo
# Modo em ~/.cache/widgets-modo: "completo" (tudo) ou "minimo" (relógio + música).
# Reabre sozinho se fechar (até 5 vezes seguidas). Log: ~/.cache/widgets.log
LOG="$HOME/.cache/widgets.log"
PY="$HOME/.config/hypr/scripts/widgets/widgets.py"
MODO="$HOME/.cache/widgets-modo"

parar() { pkill -f "widgets.sh --vigiar"; pkill -f "python3 $PY"; }

case "$1" in
    --toggle)
        if pgrep -f "python3 $PY" >/dev/null; then
            # aberto: completo → mínimo (o widgets.py percebe sozinho); mínimo → desliga
            if [ "$(cat "$MODO" 2>/dev/null)" = completo ]; then echo minimo > "$MODO"; else parar; fi
            exit 0
        fi
        echo completo > "$MODO" ;;   # desligado → abre no completo
    --vigiar)
        falhas=0
        while [ $falhas -lt 5 ]; do
            inicio=$(date +%s)
            # gtk4-layer-shell precisa ser carregado antes da libwayland
            LD_PRELOAD=/usr/lib64/libgtk4-layer-shell.so.0 python3 "$PY" >>"$LOG" 2>&1
            st=$?
            echo "$(date '+%F %T') widgets saiu (código $st)" >>"$LOG"
            [ $(( $(date +%s) - inicio )) -gt 60 ] && falhas=0 || falhas=$((falhas + 1))
            sleep 1
        done
        exit 0 ;;
esac

parar; sleep 0.3
tail -n 200 "$LOG" > "$LOG.tmp" 2>/dev/null && mv "$LOG.tmp" "$LOG"
setsid -f "$0" --vigiar >/dev/null 2>&1
