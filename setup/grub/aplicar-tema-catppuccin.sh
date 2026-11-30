#!/bin/bash
# Instala o tema Catppuccin do GRUB.
#   pkexec ./setup/grub/aplicar-tema-catppuccin.sh [pasta-do-tema]
# Padrão: /boot/grub2/themes/catppuccin. Na primeira vez, aponte o GRUB pra ele:
#   GRUB_THEME="/boot/grub2/themes/catppuccin/theme.txt" em /etc/default/grub
#   grub2-mkconfig -o /boot/grub2/grub.cfg
set -e
AQUI="$(dirname "$(readlink -f "$0")")"
DESTINO="${1:-/boot/grub2/themes/catppuccin}"
if [ -d "$DESTINO" ]; then   # guarda o que estava lá
    mkdir -p "$AQUI/backup"
    cp -a "$DESTINO/." "$AQUI/backup/"
fi
mkdir -p "$DESTINO"
cp -a "$AQUI/tema-catppuccin/." "$DESTINO/"
echo "Tema Catppuccin instalado em $DESTINO."
