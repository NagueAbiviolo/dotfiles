#!/bin/bash
# Super+C: conta-gotas. Clique em qualquer lugar da tela e o hex da cor vai pra área de transferência.
cor=$(hyprpicker -a -f hex) && [ -n "$cor" ] && notify-send "Cor copiada" "$cor"
