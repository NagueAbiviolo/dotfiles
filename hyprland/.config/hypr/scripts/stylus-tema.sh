#!/bin/bash
# Gera o pacote Catppuccin do Stylus com a cor de destaque escolhida e oferece importar.
#   stylus-tema.sh <cor>         (chamado pelo tema.sh)
#   stylus-tema.sh --atualizar   baixa a versão nova do pacote oficial (só quando você pedir)
# O Stylus não aceita comandos de fora: a importação é manual (Gerenciar → Importar),
# mas a notificação abre a página e deixa o caminho do arquivo copiado.
URL=https://github.com/catppuccin/userstyles/releases/download/all-userstyles-export/import.json
if [ "$1" = "--atualizar" ]; then
    DIR="$HOME/.cache/stylus-catppuccin"; mkdir -p "$DIR"
    curl -fsSL -o "$DIR/import.json.tmp" "$URL" || { rm -f "$DIR/import.json.tmp"; echo "falha no download" >&2; exit 1; }
    [ -s "$DIR/import.json" ] && echo "antes:  $(sha256sum < "$DIR/import.json" | cut -c1-16)  $(stat -c %s "$DIR/import.json") bytes"
    mv "$DIR/import.json.tmp" "$DIR/import.json"
    echo "agora:  $(sha256sum < "$DIR/import.json" | cut -c1-16)  $(stat -c %s "$DIR/import.json") bytes"
    cor=$(cat "$HOME/.config/tema/destaque" 2>/dev/null); [ -n "$cor" ] || exit 0
    exec "$0" "$cor"
fi
cor="$1"; [ -z "$cor" ] && exit 1
PERFIL=$(ls -d "$HOME"/.config/mozilla/firefox/*.default-release 2>/dev/null | head -1)
[ -d "$PERFIL" ] || exit 0
DIR="$HOME/.cache/stylus-catppuccin"; mkdir -p "$DIR"
BASE="$DIR/import.json"; SAIDA="$DIR/catppuccin-$cor.json"

# pacote oficial (catppuccin/userstyles): baixa só se não existir; depois fica fixo até --atualizar
# (a release é "móvel", sem versão numerada, então fixar = não renovar sozinho)
if [ ! -s "$BASE" ]; then
    curl -fsSL -o "$BASE.tmp" "$URL" && mv "$BASE.tmp" "$BASE" || rm -f "$BASE.tmp"
fi
[ -s "$BASE" ] || exit 0

python3 - "$BASE" "$SAIDA" "$cor" <<'PY'
import json, sys
base, saida, cor = sys.argv[1:]
estilos = []
for e in json.load(open(base)):
    if not isinstance(e, dict) or "usercssData" not in e:
        continue   # o 1º item são configurações globais do Stylus: não mexe nas suas
    v = e["usercssData"].get("vars", {}).get("accentColor")
    if v and any(o.get("value") == cor for o in v.get("options", [])):
        v["value"] = cor
    estilos.append(e)
json.dump(estilos, open(saida, "w"))
PY

# UUID interno do Stylus nesse perfil (pra abrir a página de gerenciar)
uuid=$(python3 -c "
import json,re,sys
t=open(sys.argv[1]).read()
m=re.search(r'user_pref\(\"extensions.webextensions.uuids\", \"(.*?)\"\);', t)
print(json.loads(m.group(1).encode().decode('unicode_escape')).get('{7a7a4a92-a2a0-41d1-9fd7-1e92480d612d}','')) if m else None
" "$PERFIL/prefs.js")

# notificação com botão (roda em segundo plano pra não travar o tema.sh)
(
    acao=$(notify-send -t 30000 -i preferences-color -A abrir="Atualizar no Stylus" \
        "Stylus: sites em $cor" \
        "1. Clique no botão abaixo (abre o Stylus)\n2. No Stylus, botão Importar (coluna da esquerda)\n3. Na janela de arquivo: Ctrl+L, Ctrl+V, Enter\n4. Confirme")
    if [ "$acao" = "abrir" ]; then
        printf '%s' "$SAIDA" | wl-copy
        [ -n "$uuid" ] && firefox --new-tab "moz-extension://$uuid/manage.html" >/dev/null 2>&1 &
    fi
) >/dev/null 2>&1 &
disown
