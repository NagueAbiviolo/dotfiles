#!/usr/bin/env python3
# Converte `hyprctl binds -j` numa lista legível (só atalhos com description)
import json, sys

MODS = [(64, "Super"), (4, "Ctrl"), (8, "Alt"), (1, "Shift")]
NOMES = {"Return": "Enter", "Space": "Espaço", "left": "←", "right": "→", "up": "↑", "down": "↓",
         "mouse_down": "Rodinha ↓", "mouse_up": "Rodinha ↑", "mouse:272": "Clique esq.",
         "mouse:273": "Clique dir.", "Print": "PrtSc"}

for b in json.load(sys.stdin):
    if not b.get("description"):
        continue
    k = b["key"]
    partes = [n for bit, n in MODS if b["modmask"] & bit]
    partes.append(NOMES.get(k, k.upper() if len(k) == 1 else k))
    print(f"{' + '.join(partes):<22} {b['description']}")
