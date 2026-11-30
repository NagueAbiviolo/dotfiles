#!/bin/bash
# Visualizador do cava pra waybar: imprime barras ▁▂▃▄▅▆▇█ (some quando não tem som)
barras="▁▂▃▄▅▆▇█"
conf="/tmp/waybar-cava-$$.conf"
cat > "$conf" <<CFG
[general]
bars = 12
framerate = 30
[input]
method = pulse
[output]
method = raw
raw_target = /dev/stdout
data_format = ascii
ascii_max_range = 7
bar_delimiter = 59
CFG
trap "rm -f $conf" EXIT
cava -p "$conf" | while IFS= read -r linha; do
    linha=${linha%;}
    if [[ "$linha" =~ ^(0;)*0?$ ]]; then echo ""; continue; fi
    saida=""
    IFS=';' read -ra vals <<< "$linha"
    for v in "${vals[@]}"; do saida+="${barras:$v:1}"; done
    echo "$saida"
done
