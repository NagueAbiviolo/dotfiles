# Barra de abas do kitty (tab_bar_style custom): pílulas arredondadas, ícone do programa
# rodando em cada aba, e a pasta atual à direita. Cores vêm do current-theme.conf
# (aba ativa = active_tab_background = cor de destaque do tema.sh).
import os

from kitty.boss import get_boss
from kitty.fast_data_types import Screen, get_options
from kitty.tab_bar import DrawData, ExtraData, TabBarData, as_rgb
from kitty.utils import color_as_int

# (ícones Nerd Font escritos como \u... pra não se perderem ao editar o arquivo)
ESQ, DIR = "", ""   # pontas arredondadas
PASTA, TERMINAL = "", ""
ICONES = {
    "nvim": "", "vim": "", "vi": "", "nano": "", "hx": "",
    "git": "\U000f02a2", "lazygit": "\U000f02a2", "gh": "",
    "python": "\U000f0320", "python3": "\U000f0320", "ipython": "\U000f0320", "uv": "\U000f0320", "pip": "\U000f0320",
    "node": "", "npm": "", "npx": "", "pnpm": "", "bun": "", "deno": "",
    "cargo": "", "rustc": "", "go": "",
    "docker": "\U000f0868", "podman": "\U000f0868", "docker-compose": "\U000f0868",
    "ssh": "\U000f08c0", "btop": "\U000f04c5", "htop": "\U000f04c5", "top": "\U000f04c5",
    "claude": "\U000f06a9", "man": "\U000f05d7", "less": "\U000f0219", "bat": "\U000f0219",
    "make": "", "gcc": "", "cmake": "",
    "dnf": "", "sudo": "\U000f0483", "pkexec": "\U000f0483",
    "psql": "", "mysql": "", "redis-cli": "",
    "ffmpeg": "", "yt-dlp": "", "fastfetch": "",
}
SHELLS = {"zsh", "bash", "fish", "sh"}
HOME = os.path.expanduser("~")


def _cor(c):
    return as_rgb(color_as_int(c))


def _programa(tab: TabBarData) -> str:
    """Nome do programa em primeiro plano na janela ativa da aba."""
    try:
        t = get_boss().tab_for_id(tab.tab_id)
        procs = t.active_window.child.foreground_processes
        if procs:
            cmd = procs[-1]["cmdline"] or [""]
            nome = os.path.basename(cmd[0])
            # "python3 script.py" / "node x" → mostra o interpretador; "sudo dnf" → dnf
            if nome in ("sudo", "pkexec") and len(cmd) > 1:
                nome = os.path.basename(cmd[1])
            return nome
    except Exception:
        pass
    return ""


def _icone(prog: str) -> str:
    if not prog or prog in SHELLS:
        return PASTA   # shell parado = pasta
    if prog in ICONES:
        return ICONES[prog]
    for k, v in ICONES.items():   # python3.11, node18...
        if prog.startswith(k):
            return v
    return TERMINAL


def _pasta_atual() -> str:
    try:
        w = get_boss().active_window
        cwd = w.cwd_of_child or ""
    except Exception:
        return ""
    if cwd.startswith(HOME):
        cwd = "~" + cwd[len(HOME):]
    return cwd


def draw_tab(draw_data: DrawData, screen: Screen, tab: TabBarData, before: int,
             max_title_length: int, index: int, is_last: bool, extra_data: ExtraData) -> int:
    opts = get_options()
    fundo_barra = _cor(opts.tab_bar_background or draw_data.default_bg)
    if tab.is_active:
        fg, bg = _cor(opts.active_tab_foreground), _cor(opts.active_tab_background)
    else:
        fg, bg = _cor(opts.inactive_tab_foreground), _cor(opts.inactive_tab_background)

    titulo = tab.title.strip()
    if titulo.startswith(HOME):
        titulo = "~" + titulo[len(HOME):]
    if len(titulo) > max_title_length:
        titulo = "…" + titulo[-(max_title_length - 1):]
    sino = "\U000f009e " if tab.needs_attention else ""
    texto = f"{sino}{_icone(_programa(tab))} {titulo}"

    # ponta esquerda
    screen.cursor.bg, screen.cursor.fg = fundo_barra, bg
    screen.draw(ESQ)
    # miolo
    screen.cursor.bg, screen.cursor.fg = bg, fg
    screen.cursor.bold = tab.is_active
    screen.draw(texto)
    screen.cursor.bold = False
    # ponta direita + espaço
    screen.cursor.bg, screen.cursor.fg = fundo_barra, bg
    screen.draw(DIR)
    screen.cursor.fg = 0
    screen.draw(" ")
    fim = screen.cursor.x

    # pasta atual alinhada à direita, depois da última aba
    if is_last:
        pasta = _pasta_atual()
        if pasta:
            pasta = f"\uf07c {pasta} "
            livre = screen.columns - screen.cursor.x - 1
            if len(pasta) > livre:
                pasta = " …" + pasta[-(livre - 2):] if livre > 6 else ""
            if pasta:
                screen.cursor.x = screen.columns - len(pasta) - 1
                screen.cursor.bg = fundo_barra
                screen.cursor.fg = _cor(opts.inactive_border_color)
                screen.cursor.italic = True
                screen.draw(pasta)
                screen.cursor.italic = False
    return fim
