#!/bin/bash
# Instala o tema Plymouth Catppuccin e recria o initramfs.
# Rodar: pkexec ./setup/plymouth/aplicar.sh   |   Desfazer: pkexec plymouth-set-default-theme -R bgrt
set -e
AQUI="$(dirname "$(readlink -f "$0")")"
rm -rf /usr/share/plymouth/themes/catppuccin
cp -a "$AQUI/catppuccin" /usr/share/plymouth/themes/catppuccin
chown -R root:root /usr/share/plymouth/themes/catppuccin
restorecon -R /usr/share/plymouth/themes/catppuccin 2>/dev/null || true
plymouth-set-default-theme -R catppuccin
echo "OK: tema atual = $(plymouth-set-default-theme)"
