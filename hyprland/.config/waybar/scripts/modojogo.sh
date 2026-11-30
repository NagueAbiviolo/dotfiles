#!/bin/bash
# Indicador do modo jogo na waybar: só aparece quando está ligado (Super+G / Super+A).
# Atualiza na hora via sinal (conf/modos.lua manda pkill -RTMIN+8 waybar).
if grep -q '^jogo=1' "$XDG_RUNTIME_DIR/hypr-modos" 2>/dev/null; then
    icone=$'\U000f02b4'   # controle de videogame
    printf '{"text":"%s","tooltip":"Modo jogo ligado (clique ou Super+G pra desligar)","class":"ligado"}\n' "$icone"
else
    printf '{"text":"","class":"desligado"}\n'
fi
