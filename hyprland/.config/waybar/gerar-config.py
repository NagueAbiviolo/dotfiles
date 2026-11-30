#!/usr/bin/env python3
"""Gera ~/.config/waybar/config.jsonc.

Os ícones Nerd Font ficam aqui como números (chr(0x...)) e o JSON sai só com ASCII
(\\uXXXX), porque editar o arquivo com os ícones direto fazia eles sumirem.
Pra mudar a barra: edite este script e rode `python3 ~/.config/waybar/gerar-config.py`
(a waybar recarrega sozinha com `pkill -SIGUSR2 waybar`).
"""
import json
from pathlib import Path

i = chr  # i(0xF30A) → ícone


def cor_destaque():
    """Cor de destaque atual (~/.config/tema), pro mês do calendário."""
    try:
        t = Path.home() / ".config/tema"
        nome = (t / "destaque").read_text().strip()
        for l in (t / "paleta").read_text().splitlines():
            p = l.split()
            if len(p) >= 2 and p[0] == nome:
                return p[1]
    except OSError:
        pass
    return "cba6f7"

# ---------- ícones ----------
FEDORA = i(0xF30A)
BOLA, BOLA_VAZIA = i(0xF111), i(0xF10C)
PLAY, PAUSE, STOP, MUSICA = i(0xF040A), i(0xF03E4), i(0xF04DB), i(0xF075A)
CALENDARIO = i(0xF00ED)
CPU, RAM = i(0xF0EE0), i(0xF035B)
VOL_BAIXO, VOL_MEDIO, VOL_ALTO, VOL_MUDO, FONE = i(0xF057F), i(0xF0580), i(0xF057E), i(0xF0581), i(0xF02CB)
CABO, WIFI, SEM_REDE = i(0xF0200), i(0xF05A9), i(0xF05AA)
SINO, SINO_OFF, PONTO = i(0xF009A), i(0xF009B), i(0x25CF)
ENERGIA = i(0xF0425)
JOGO = i(0xF02B4)
CAFE, CAFE_VAZIO = i(0xF0176), i(0xF06CA)
JANELA = i(0xF2D2)

# app (regex da classe da janela) → ícone, mostrados dentro do workspace
APPS = {
    "class<org.mozilla.firefox|firefox>": i(0xF0239),
    "class<kitty>": i(0xF011B),
    "class<[Cc]ode|com.microsoft.VSCode|code-oss>": i(0xF0A1E),
    "class<org.gnome.Nautilus|nautilus|thunar|Thunar>": i(0xF024B),
    "class<dev.vencord.Vesktop|vesktop|discord>": i(0xF066F),
    "class<com.github.th-ch.youtube-music>": i(0xF075A),
    "class<[Cc]hromium.*|google-chrome.*>": i(0xF02AF),
    "class<com.bitwarden.desktop|Bitwarden>": i(0xF0498),
    "class<zapzap|com.rtosta.zapzap>": i(0xF05A3),
    "class<io.ente.auth>": i(0xF09AF),
    "class<Insomnia>": i(0xF109B),
    "class<libreoffice-writer>": i(0xF022C),
    "class<libreoffice-calc>": i(0xF021B),
    "class<libreoffice-impress>": i(0xF0227),
    "class<libreoffice.*|soffice>": i(0xF0219),
    "class<[Ss]team.*>": i(0xF04D3),
    "class<com.obsproject.Studio|obs>": i(0xF044A),
    "class<[Gg]imp.*>": i(0xF03D8),
    "class<GameMaker.*|gamemaker.*>": i(0xF0296),
    "class<org.pulseaudio.pavucontrol|pavucontrol>": i(0xF057E),
    "class<[Mm]ysql-workbench.*|MySQL Workbench>": i(0xF01BC),
    "class<seletor.wallpapers>": i(0xF02E9),
    "class<org.gnome.Settings|gnome-control-center>": i(0xF0493),
}

# ---------- módulos ----------
mod = {
    "custom/logo": {"format": FEDORA, "tooltip": False, "on-click": "fuzzel"},

    "hyprland/workspaces": {
        "format": "{icon} {windows}",
        "format-icons": {"active": BOLA, "default": BOLA, "empty": BOLA_VAZIA, "urgent": BOLA},
        "persistent-workspaces": {"*": 5},
        "window-rewrite": APPS,
        "window-rewrite-default": JANELA,
        "format-window-separator": " ",
        "on-scroll-up": "hyprctl dispatch 'hl.dsp.focus({ workspace = \"e+1\" })'",
        "on-scroll-down": "hyprctl dispatch 'hl.dsp.focus({ workspace = \"e-1\" })'",
    },

    "mpris": {
        "format": "{status_icon}  {title} <span alpha='60%'>· {artist}</span>",
        "format-paused": "{status_icon}  {title}",
        "status-icons": {"playing": PLAY, "paused": PAUSE, "stopped": STOP},
        "title-len": 28, "artist-len": 18,
        "on-click": "playerctl play-pause",
        "on-scroll-up": "playerctl next", "on-scroll-down": "playerctl previous",
        "tooltip-format": MUSICA + "  {title}\n{artist} — {album}",
    },
    "custom/cava": {"exec": "~/.config/waybar/scripts/cava.sh", "format": "{}", "tooltip": False},

    "clock": {
        "format": "{:%H:%M}",
        "format-alt": CALENDARIO + "  {:%A, %d de %B}",
        "tooltip-format": "<tt>{calendar}</tt>",
        "calendar": {"mode": "month", "format": {
            # "months" é trocado pelo tema.sh (cor de destaque)
            "months": f"<span color='#{cor_destaque()}'><b>{{}}</b></span>",
            "weekdays": "<span color='#7f849c'><b>{}</b></span>",
            "today": "<span color='#f38ba8'><b><u>{}</u></b></span>",
        }},
    },

    # indicadores que só aparecem quando ligados
    "custom/modojogo": {
        "exec": "~/.config/waybar/scripts/modojogo.sh", "return-type": "json",
        "interval": 30, "signal": 8, "on-click": "hyprctl eval 'modos.jogo()'",
    },
    "idle_inhibitor": {
        "format": "{icon}", "format-icons": {"activated": CAFE, "deactivated": CAFE_VAZIO},
        "tooltip-format-activated": "Tela não apaga nem bloqueia (clique pra desligar)",
        "tooltip-format-deactivated": "Clique pra a tela não apagar/bloquear",
    },

    # pílula de sistema: ícone colorido + número neutro
    "group/sistema": {"orientation": "horizontal", "modules": ["cpu", "memory", "pulseaudio", "network"]},
    "cpu": {"format": "<span color='#89b4fa'>" + CPU + "</span> {usage}%", "interval": 3, "on-click": "kitty -e btop"},
    "memory": {"format": "<span color='#a6e3a1'>" + RAM + "</span> {percentage}%", "interval": 5,
               "tooltip-format": "{used:0.1f} / {total:0.1f} GiB"},
    "pulseaudio": {
        "format": "<span color='#fab387'>{icon}</span> {volume}%",
        "format-muted": "<span color='#f38ba8'>" + VOL_MUDO + "</span> mudo",
        "format-icons": {"default": [VOL_BAIXO, VOL_MEDIO, VOL_ALTO], "headphone": FONE},
        "on-click": "pavucontrol", "on-click-right": "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle",
        "scroll-step": 5,
    },
    "network": {
        "format-ethernet": "<span color='#74c7ec'>" + CABO + "</span>",
        "format-wifi": "<span color='#74c7ec'>" + WIFI + "</span> {signalStrength}%",
        "format-disconnected": "<span color='#f38ba8'>" + SEM_REDE + "</span>",
        "tooltip-format": "{ifname}: {ipaddr}\n↓ {bandwidthDownBytes}   ↑ {bandwidthUpBytes}",
        "on-click": "nm-connection-editor",
    },

    "tray": {"spacing": 8, "icon-size": 16},

    # pílula de controle: notificações + energia
    "group/controle": {"orientation": "horizontal", "modules": ["custom/notificacao", "custom/energia"]},
    "custom/notificacao": {
        "tooltip": False, "format": "{icon}", "return-type": "json", "escape": True,
        "format-icons": {
            "notification": SINO + "<span foreground='#f38ba8'><sup>" + PONTO + "</sup></span>",
            "none": SINO,
            "dnd-notification": SINO_OFF + "<span foreground='#f38ba8'><sup>" + PONTO + "</sup></span>",
            "dnd-none": SINO_OFF,
            "inhibited-notification": SINO + "<span foreground='#f38ba8'><sup>" + PONTO + "</sup></span>",
            "inhibited-none": SINO,
            "dnd-inhibited-notification": SINO_OFF + "<span foreground='#f38ba8'><sup>" + PONTO + "</sup></span>",
            "dnd-inhibited-none": SINO_OFF,
        },
        "exec-if": "which swaync-client", "exec": "swaync-client -swb",
        "on-click": "swaync-client -t -sw", "on-click-right": "swaync-client -d -sw",
    },
    "custom/energia": {"format": ENERGIA, "tooltip": False, "on-click": "~/.config/waybar/scripts/energia.sh"},
}

comum = {"layer": "top", "position": "top", "height": 36,
         "margin-top": 6, "margin-left": 10, "margin-right": 10, "spacing": 6}

# barra completa em todos os monitores, menos o em pé
principal = {**comum, "output": "!HDMI-A-1", "name": "principal",
             "modules-left": ["custom/logo", "hyprland/workspaces", "mpris", "custom/cava"],
             "modules-center": ["clock"],
             "modules-right": ["custom/modojogo", "idle_inhibitor", "group/sistema", "tray", "group/controle"],
             **mod}
# monitor em pé (1080 de largura): só o essencial
em_pe = {**comum, "output": ["HDMI-A-1"], "name": "em-pe",
         "modules-left": ["custom/logo", "hyprland/workspaces"],
         "modules-center": ["clock"],
         "modules-right": ["custom/modojogo", "group/controle"],
         **mod}

saida = Path.home() / ".config/waybar/config.jsonc"
saida.write_text("// GERADO por ~/.config/waybar/gerar-config.py — edite lá e rode o script.\n"
                 + json.dumps([principal, em_pe], indent=2, ensure_ascii=True) + "\n")
print("ok:", saida)
