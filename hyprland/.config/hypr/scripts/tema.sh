#!/bin/bash
# Troca a cor de destaque do Catppuccin Mocha em tudo de uma vez.
#   tema.sh          abre o menu (fuzzel, com amostra da cor)
#   tema.sh blue     aplica direto
# Paleta: ~/.config/tema/paleta  ·  escolhido: ~/.config/tema/destaque
# Backup dos arquivos de antes do tema: ~/.config/tema/backup-antes-do-tema.tar.gz
C="$HOME/.config"
PALETA="$C/tema/paleta"
AMOSTRAS="$HOME/.cache/tema-amostras"

hex_de() { awk -v n="$1" '$1==n {print $2}' "$PALETA"; }
par_de() { awk -v n="$1" '$1==n {print $3}' "$PALETA"; }

nome="$1"
if [ -z "$nome" ]; then
    pidof -x fuzzel >/dev/null && { pkill -x fuzzel; exit 0; }
    atual=$(cat "$C/tema/destaque" 2>/dev/null)
    mkdir -p "$AMOSTRAS"
    nome=$(grep -v '^#' "$PALETA" | while read -r n h _; do
               a="$AMOSTRAS/$h.png"
               [ -f "$a" ] || magick -size 64x64 xc:none -fill "#$h" -draw "circle 32,32 32,4" "$a"
               marca=""; [ "$n" = "$atual" ] && marca="  (atual)"
               printf '%s%s\0icon\x1f%s\n' "$n" "$marca" "$a"
           done | fuzzel --dmenu --prompt "  destaque: " --lines 14 --width 26)
    nome="${nome%% *}"
fi
[ -z "$nome" ] && exit 0

h=$(hex_de "$nome")
[ -z "$h" ] && { echo "cor desconhecida: $nome (veja $PALETA)" >&2; exit 1; }
h2=$(hex_de "$(par_de "$nome")")

# --- arquivos ---
sed -i --follow-symlinks -E "s/^(@define-color accent +)#[0-9a-f]{6};/\1#$h;/; s/^(@define-color accent2 +)#[0-9a-f]{6};/\1#$h2;/" \
    "$C/waybar/style.css" "$C/swaync/style.css" "$C/wofi/wallpaper.css" "$C/nwg-dock-hyprland/style.css"
sed -i --follow-symlinks -E "s/(\"months\": \"<span color=')#[0-9a-f]{6}/\1#$h/" "$C/waybar/config.jsonc"
sed -i --follow-symlinks -E "s/^(@define-color accent(_bg)?_color )#[0-9a-f]{6};/\1#$h;/" "$C/gtk-3.0/gtk.css" "$C/gtk-4.0/gtk.css"
sed -i --follow-symlinks -E "s/^(\\\$accent += rgb\()[0-9a-f]{6}/\1$h/" "$C/hypr/hyprlock.conf"
sed -i --follow-symlinks -E "s/^((prompt|match|selection-match|border)=)[0-9a-f]{6}/\1$h/" "$C/fuzzel/fuzzel.ini"
sed -i --follow-symlinks -E "s/^((active_border_color|active_tab_background|cursor|cursor_trail_color|visual_bell_color) +)#[0-9a-f]{6}/\1#$h/" "$C/kitty/current-theme.conf"
# seleção do kitty: destaque 35% por cima do fundo (#1e1e2e), já que o kitty não aceita transparência ali
sel=$(python3 -c "b=(0x1e,0x1e,0x2e); a=bytes.fromhex('$h'); print(''.join(f'{round(x+(y-x)*0.35):02x}' for x,y in zip(b,a)))")
sed -i --follow-symlinks -E "s/^(selection_background +)#[0-9a-f]{6}/\1#$sel/" "$C/kitty/current-theme.conf"
sed -i --follow-symlinks -E "s/^(accent = \")#[0-9a-f]{6}/\1#$h/" "$C/starship.toml"
# YouTube Music (th-ch): o CSS só é lido ao abrir o app (reiniciado lá embaixo)
sed -i --follow-symlinks -E "s/(--ctp-accent: )#[0-9a-f]{6}/\1#$h/; s/(--ctp-accent2: )#[0-9a-f]{6}/\1#$h2/" "$C/YouTube Music/themes/catppuccin.css"
# Firefox: userChrome.css (perfil XDG; o Firefox só relê ao abrir)
for uc in "$C"/mozilla/firefox/*/chrome/user{Chrome,Content}.css; do
    [ -f "$uc" ] && sed -i --follow-symlinks -E "s/^( +--ctp-accent: )#[0-9a-f]{6};/\1#$h;/" "$uc"
done
echo "$nome" > "$C/tema/destaque"   # o Hyprland lê daqui (conf/vars.lua)

# --- cursor do mouse: catppuccin-mocha-<cor>-cursors (baixa do repositório oficial se faltar) ---
CURSOR="catppuccin-mocha-$nome-cursors"
ICONS="$HOME/.local/share/icons"
if [ ! -f "$ICONS/$CURSOR/index.theme" ]; then
    tmp=$(mktemp -d)
    if curl -fsSL -o "$tmp/c.zip" "https://github.com/catppuccin/cursors/releases/download/v2.0.0/$CURSOR.zip" \
       && unzip -q "$tmp/c.zip" -d "$tmp" && [ -f "$tmp/$CURSOR/index.theme" ]; then
        mv "$tmp/$CURSOR" "$ICONS/"
    else
        notify-send "Tema" "Não consegui baixar o cursor $nome (sem internet?). Mantendo o atual."
    fi
    rm -rf "$tmp"
fi
if [ -f "$ICONS/$CURSOR/index.theme" ]; then
    hyprctl setcursor "$CURSOR" 24 >/dev/null
    DCONF_PROFILE="$C/hypr/dconf-profile" gsettings set org.gnome.desktop.interface cursor-theme "$CURSOR"   # apps GTK/XWayland (banco dconf do Hyprland)
fi

# --- recarregar o que está aberto ---
hyprctl eval "hl.config({ general = { col = { active_border = { colors = { 'rgb($h)', 'rgb($h2)' }, angle = 45 } } } })" >/dev/null
pkill -SIGUSR2 -x waybar          # recarrega o CSS
swaync-client -rs >/dev/null 2>&1 # recarrega o CSS das notificações
pkill -SIGUSR1 -x kitty           # kitty relê a config
# periféricos RGB: mouse Redragon M711 (OpenRGB) e teclado Basike Ba-KEY391 sem fio (serviço teclado-rgb)
# em segundo plano: a detecção do OpenRGB leva alguns segundos; o teclado precisa estar ligado
# LED não mostra pastel (vira branco): mesma tonalidade com saturação e brilho no máximo
led=$(python3 -c "import colorsys; r,g,b=bytes.fromhex('$h'); hh,_,_=colorsys.rgb_to_hsv(r/255,g/255,b/255); print(''.join(f'{round(x*255):02x}' for x in colorsys.hsv_to_rgb(hh,1,1)))")
(openrgb --noautoconnect -d "Redragon M711 Cobra" -m static -c "$led" -b 100 >/dev/null 2>&1 &)
# teclado: só escreve a cor; o serviço root teclado-rgb (~/Sistema/rice/setup/teclado-rgb) aplica e responde em "resultado"
if [ -w /run/teclado-rgb/cor ]; then
    echo "$led" > /run/teclado-rgb/cor
    (
        for _ in $(seq 40); do
            case "$(cat /run/teclado-rgb/resultado 2>/dev/null)" in
                "ok $led") exit 0 ;;
                "erro $led"|"erro cor-invalida") break ;;
            esac
            sleep 0.25
        done
        notify-send -t 4000 "Tema" "Teclado não respondeu (desligado ou dormindo?): rode tema.sh $nome de novo"
    ) &
fi
pgrep -f "bin/nwg-dock-hyprland" >/dev/null && ~/.config/hypr/scripts/dock.sh  # dock não relê CSS: reinicia
# YouTube Music só lê o CSS ao abrir: fecha e reabre (volta no scratchpad pela regra; resumeOnStart retoma a música)
YTM_BIN='/opt/YouTube Music/youtube-music'
if pgrep -fx "$YTM_BIN" >/dev/null; then
    (
        pkill -TERM -fx "$YTM_BIN"
        for _ in $(seq 40); do pgrep -fx "$YTM_BIN" >/dev/null || break; sleep 0.25; done
        hyprctl dispatch "hl.exec_cmd(\"'$YTM_BIN'\")" >/dev/null 2>&1
    ) &
fi

~/.config/hypr/scripts/stylus-tema.sh "$nome"   # sites (Stylus): gera o pacote e oferece importar
~/.config/hypr/scripts/zapzap-tema.sh "$nome"   # WhatsApp (ZapZap): compila o Catppuccin e reabre o app se estiver aberto
extra=""; pgrep -x firefox >/dev/null && extra="\nFirefox: a cor nova aparece ao reabrir"
notify-send -t 4000 -i "$AMOSTRAS/$h.png" "Tema" "Destaque: $nome$extra"
