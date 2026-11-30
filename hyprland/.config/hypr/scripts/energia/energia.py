#!/usr/bin/env python3
"""Menu de energia (Super+Shift+M e botão da waybar): tela cheia escurecida no monitor atual,
com Bloquear / Sair / Reiniciar / Desligar.

Teclado: B S R D (ou 1-4), setas + Enter, Esc fecha.
Sair/Reiniciar/Desligar esperam 3 s (dá pra cancelar com Esc; apertar de novo faz na hora).
Rodar via energia.sh (precisa do LD_PRELOAD do gtk4-layer-shell).
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk  # noqa: E402
from gi.repository import Gtk4LayerShell as Layer  # noqa: E402

HOME = Path.home()
TEMA = HOME / ".config/tema"
FOTO = Path("/var/lib/AccountsService/icons") / os.environ.get("USER", "")
ESPERA = 3  # segundos de contagem pra sair/reiniciar/desligar

# (id, rótulo, tecla, ícone Nerd Font por código, comando, precisa de contagem, verbo da contagem)
OPCOES = [
    ("bloquear", "Bloquear", "b", 0xF033E, ["hyprlock"], False, ""),
    ("sair", "Sair", "s", 0xF0343, ["hyprctl", "dispatch", "hl.dsp.exit()"], True, "Saindo"),
    ("reiniciar", "Reiniciar", "r", 0xF0709, ["systemctl", "reboot"], True, "Reiniciando"),
    ("desligar", "Desligar", "d", 0xF0425, ["systemctl", "poweroff"], True, "Desligando"),
]


def ler(p, padrao=""):
    try:
        return Path(p).read_text().strip()
    except OSError:
        return padrao


def destaque():
    nome = ler(TEMA / "destaque", "mauve")
    for linha in ler(TEMA / "paleta").splitlines():
        m = re.match(r"^(\w+)\s+([0-9a-f]{6})", linha)
        if m and m[1] == nome:
            return m[2]
    return "cba6f7"


def ligado_ha():
    s = int(float(ler("/proc/uptime", "0").split()[0]))
    h, m = divmod(s // 60, 60)
    d, h = divmod(h, 24)
    partes = ([f"{d} {'dia' if d == 1 else 'dias'}"] if d else []) + ([f"{h} h"] if h else []) + [f"{m} min"]
    return "Ligado há " + " ".join(partes)


def saudacao():
    h = time.localtime().tm_hour
    nome = os.environ.get("USER", "")
    return ("Bom dia" if 5 <= h < 12 else "Boa tarde" if 12 <= h < 18 else "Boa noite") + f", {nome}"


def monitor_atual():
    """Nome (conector) do monitor com foco no Hyprland."""
    try:
        ms = json.loads(subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True).stdout)
        return next((m["name"] for m in ms if m.get("focused")), None)
    except (OSError, ValueError):
        return None


class Energia(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="energia.menu", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.contando = None   # (opção, segundos restantes, id do timer)
        self.botoes = {}

    def do_activate(self):
        prov = Gtk.CssProvider()
        prov.load_from_string(self.css())
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_USER)
        win = Gtk.ApplicationWindow(application=self, title="energia")
        Layer.init_for_window(win)
        Layer.set_namespace(win, "energia")
        Layer.set_layer(win, Layer.Layer.OVERLAY)
        for borda in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
            Layer.set_anchor(win, borda, True)
        Layer.set_exclusive_zone(win, -1)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.EXCLUSIVE)
        nome_mon = monitor_atual()
        ms = Gdk.Display.get_default().get_monitors()
        for i in range(ms.get_n_items()):
            if ms.get_item(i).get_connector() == nome_mon:
                Layer.set_monitor(win, ms.get_item(i))
        win.add_css_class("energia")
        self.win = win

        # clicar fora dos botões fecha
        fundo = Gtk.GestureClick()
        fundo.connect("released", lambda g, n, x, y: self.quit()
                      if g.get_widget().pick(x, y, Gtk.PickFlags.DEFAULT) in (g.get_widget(), self.raiz) else None)
        win.add_controller(fundo)

        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14,
                       halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.raiz = raiz
        win.set_child(raiz)

        if FOTO.exists():
            try:
                # Gtk.Image tem tamanho fixo (o Picture esticaria até a largura dos botões)
                pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(FOTO), 256, 256, True)
                foto = Gtk.Image(gicon=pix, pixel_size=128, css_classes=["foto"], halign=Gtk.Align.CENTER)
                foto.set_overflow(Gtk.Overflow.HIDDEN)   # recorta no círculo
                raiz.append(foto)
            except GLib.Error:
                pass
        raiz.append(Gtk.Label(label=saudacao(), css_classes=["ola"]))
        self.sub = Gtk.Label(label=ligado_ha(), css_classes=["sub"])
        raiz.append(self.sub)

        linha = Gtk.Box(spacing=34, halign=Gtk.Align.CENTER, css_classes=["linha"])
        for op in OPCOES:
            linha.append(self.botao(op))
        raiz.append(linha)
        self.dica = Gtk.Label(label="B S R D  ·  setas + Enter  ·  Esc fecha", css_classes=["dica"])
        raiz.append(self.dica)

        teclas = Gtk.EventControllerKey()
        teclas.connect("key-pressed", self.ao_tecla)
        win.add_controller(teclas)
        win.present()
        self.botoes["bloquear"].grab_focus()

    def botao(self, op):
        ident, rotulo, tecla, icone, *_ = op
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        b = Gtk.Button(css_classes=["opcao", ident])
        b.set_child(Gtk.Label(label=chr(icone), css_classes=["icone"]))
        b.connect("clicked", lambda *_: self.escolher(op))
        caixa.append(b)
        caixa.append(Gtk.Label(label=rotulo, css_classes=["rotulo"]))
        caixa.append(Gtk.Label(label=tecla.upper(), css_classes=["tecla"]))
        self.botoes[ident] = b
        return caixa

    def escolher(self, op):
        ident, rotulo, _t, _i, cmd, conta, verbo = op
        if not conta or (self.contando and self.contando[0] == ident):
            self.executar(cmd)          # sem contagem, ou apertou de novo durante a contagem
            return
        self.cancelar()
        self.contando = [ident, ESPERA, None]
        for k, b in self.botoes.items():
            b.set_sensitive(k == ident)
        self.botoes[ident].add_css_class("contando")
        self.atualizar_contagem(verbo)
        self.contando[2] = GLib.timeout_add_seconds(1, self.tick, op)

    def atualizar_contagem(self, verbo):
        s = self.contando[1]
        self.sub.set_text(f"{verbo} em {s}…")
        self.sub.add_css_class("aviso")
        self.dica.set_text("Esc cancela  ·  aperte de novo pra fazer agora")

    def tick(self, op):
        self.contando[1] -= 1
        if self.contando[1] <= 0:
            self.executar(op[4])
            return False
        self.atualizar_contagem(op[6])
        return True

    def cancelar(self):
        if not self.contando:
            return False
        if self.contando[2]:
            GLib.source_remove(self.contando[2])
        self.botoes[self.contando[0]].remove_css_class("contando")
        for b in self.botoes.values():
            b.set_sensitive(True)
        self.contando = None
        self.sub.set_text(ligado_ha())
        self.sub.remove_css_class("aviso")
        self.dica.set_text("B S R D  ·  setas + Enter  ·  Esc fecha")
        return True

    def executar(self, cmd):
        self.win.set_visible(False)
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        GLib.timeout_add(150, self.quit)

    def ao_tecla(self, _c, tecla, _code, _mod):
        if tecla == Gdk.KEY_Escape:
            if not self.cancelar():
                self.quit()
            return True
        nome = (Gdk.keyval_name(tecla) or "").lower()
        for n, op in enumerate(OPCOES, 1):
            if nome in (op[2], str(n), f"kp_{n}"):
                self.escolher(op)
                return True
        return False   # setas/Tab/Enter: navegação padrão do GTK

    def css(self):
        return f"""
        @define-color accent #{destaque()};
        @define-color base #1e1e2e; @define-color surface0 #313244; @define-color surface1 #45475a;
        @define-color text #cdd6f4; @define-color subtext #a6adc8; @define-color overlay #7f849c;
        window.energia {{ background: alpha(#11111b, 0.55); font-family: "Maple Mono NF", "JetBrainsMono Nerd Font"; color: @text; }}
        .foto {{ border-radius: 999px; border: 3px solid @accent; margin-bottom: 6px;
                 box-shadow: 0 6px 30px alpha(black, 0.5); }}
        .ola {{ font-size: 34px; font-weight: bold; }}
        .sub {{ font-size: 17px; color: @subtext; font-style: italic; margin-bottom: 30px; }}
        .sub.aviso {{ color: #f9e2af; font-weight: bold; font-style: normal; }}
        button.opcao {{ min-width: 128px; min-height: 128px; border-radius: 999px; padding: 0;
                        background: alpha(@base, 0.85); border: 2px solid alpha(@surface1, 0.9);
                        box-shadow: 0 6px 24px alpha(black, 0.35); color: @text;
                        transition: all 160ms ease; }}
        button.opcao .icone {{ font-size: 50px; }}
        button.opcao:hover, button.opcao:focus-visible, button.opcao:focus {{
            background: @accent; color: @base; border-color: @accent;
            box-shadow: 0 0 0 6px alpha(@accent, 0.25), 0 8px 30px alpha(black, 0.4); }}
        button.opcao.desligar:hover, button.opcao.desligar:focus {{ background: #f38ba8; border-color: #f38ba8;
            box-shadow: 0 0 0 6px alpha(#f38ba8, 0.25), 0 8px 30px alpha(black, 0.4); }}
        button.opcao.contando {{ background: #f9e2af; border-color: #f9e2af; color: @base;
            box-shadow: 0 0 0 8px alpha(#f9e2af, 0.3); }}
        button.opcao:disabled {{ opacity: 0.35; }}
        .rotulo {{ font-size: 18px; font-weight: bold; }}
        .tecla {{ font-size: 13px; color: @overlay; background: alpha(@surface0, 0.8);
                  border-radius: 6px; padding: 1px 8px; margin: 0 52px; }}
        .dica {{ margin-top: 34px; font-size: 13px; color: @overlay; }}
        """


if __name__ == "__main__":
    Energia().run([])
