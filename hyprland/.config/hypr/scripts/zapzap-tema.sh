#!/bin/bash
# Tema Catppuccin Mocha no ZapZap (WhatsApp) com a cor de destaque escolhida.
#   zapzap-tema.sh <cor>   (chamado pelo tema.sh)
# Fonte: o estilo "WhatsApp Web Catppuccin" do pacote congelado do Stylus
# (~/.cache/stylus-catppuccin/import.json, atualizado só com stylus-tema.sh --atualizar)
# + a lib do Catppuccin baixada uma vez em ~/.config/tema/zapzap/catppuccin-lib-v1.less.
# É LESS: compila com lessc (npm, ~/.local/bin) e tira o @-moz-document (o ZapZap injeta direto na página).
# O ZapZap só aplica o CSS ao carregar: se estiver aberto, fecha e reabre.
cor="$1"; [ -z "$cor" ] && exit 1
APP=com.rtosta.zapzap
flatpak info "$APP" >/dev/null 2>&1 || exit 0
SRC="$HOME/.config/tema/zapzap"
LIB="$SRC/catppuccin-lib-v1.less"
BASE="$HOME/.cache/stylus-catppuccin/import.json"
CACHE="$HOME/.cache/zapzap-catppuccin"
DADOS="$HOME/.var/app/$APP/data/ZapZap/customizations/global/css"
CONF="$HOME/.var/app/$APP/config/ZapZap/ZapZap.conf"
LESSC="$HOME/.local/bin/lessc"
[ -s "$LIB" ] && [ -s "$BASE" ] && [ -x "$LESSC" ] || exit 0
mkdir -p "$CACHE" "$DADOS"

# compila (cache por cor; refaz se o pacote congelado ou a lib mudarem)
css="$CACHE/catppuccin-$cor.css"
if [ ! -s "$css" ] || [ "$BASE" -nt "$css" ] || [ "$LIB" -nt "$css" ]; then
    tmp=$(mktemp -d)
    python3 -I - "$BASE" "$LIB" "$cor" "$tmp/in.less" <<'PY' || { rm -rf "$tmp"; exit 1; }
import json, sys
base, lib, cor, saida = sys.argv[1:]
estilo = next(e for e in json.load(open(base)) if isinstance(e, dict) and e.get("name") == "WhatsApp Web Catppuccin")
src = estilo["sourceCode"].replace('@import "https://userstyles.catppuccin.com/lib/std/v1.less";', f'@import "{lib}";')
vars_ = f"@lightFlavor: mocha;\n@darkFlavor: mocha;\n@accentColor: {cor};\n@lighterMessages: 0;\n"
open(saida, "w").write(vars_ + src)
PY
    "$LESSC" "$tmp/in.less" "$tmp/out.css" >/dev/null 2>&1 || { rm -rf "$tmp"; exit 1; }
    python3 -I - "$tmp/out.css" "$css" <<'PY' || { rm -rf "$tmp"; exit 1; }
import sys
t = open(sys.argv[1]).read()
abre = '@-moz-document domain("web.whatsapp.com") {'
i = t.index(abre)
corpo = t[i + len(abre):t.rindex("}")]
open(sys.argv[2], "w").write("/* Catppuccin Mocha para WhatsApp Web, gerado por zapzap-tema.sh */\n" + corpo.strip() + "\n")
PY
    rm -rf "$tmp"
fi
cp "$css" "$DADOS/catppuccin.css"

# liga as personalizações CSS globais no ZapZap.conf (com o app fechado, senão ele sobrescreve ao sair)
ligar() {
    python3 -I - "$CONF" <<'PY'
import re, sys
p = sys.argv[1]
try: t = open(p).read()
except FileNotFoundError: t = ""
chave = "global\\css\\enabled=true"
if re.search(r"^global\\css\\enabled=true$", t, re.M): sys.exit(0)
if re.search(r"^global\\css\\enabled=.*$", t, re.M):
    t = re.sub(r"^global\\css\\enabled=.*$", chave.replace("\\", "\\\\"), t, flags=re.M)
elif re.search(r"^\[custom\]$", t, re.M):
    t = re.sub(r"^\[custom\]$", "[custom]\n" + chave.replace("\\", "\\\\"), t, count=1, flags=re.M)
else:
    t = t.rstrip("\n") + "\n\n[custom]\n" + chave + "\n"
open(p, "w").write(t)
PY
}

if pgrep -f "bwrap .* zapzap" >/dev/null || pgrep -x zapzap >/dev/null; then
    (
        flatpak kill "$APP" 2>/dev/null
        for _ in $(seq 40); do flatpak ps --columns=application 2>/dev/null | grep -qx "$APP" || break; sleep 0.25; done
        ligar
        hyprctl dispatch "hl.exec_cmd(\"flatpak run $APP\")" >/dev/null 2>&1 || setsid -f flatpak run "$APP" >/dev/null 2>&1
    ) &
else
    ligar
fi
