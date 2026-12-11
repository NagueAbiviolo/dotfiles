#!/usr/bin/env python3
"""Seletor de papel de parede (Super+W): grade de miniaturas com filtros por
categoria, cor (Catppuccin) e origem, busca por nome e botão "aleatório".

Clique aplica (via ../wallpaper.sh) e fecha. Esc fecha. Digitar já busca.
Os dados vêm de indexar.py (rodado sozinho ao abrir se houver imagem nova).
"""
import json
import os
import random
import subprocess
import sys
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, GObject, Gtk  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import indexar  # noqa: E402

HOME = Path.home()
WALLPAPER_SH = HOME / ".config/hypr/scripts/wallpaper.sh"
ESTADO = HOME / ".cache/wallpaper-seletor.json"
ATUAL = {"horizontal": HOME / ".cache/wallpaper-atual", "vertical": HOME / ".cache/wallpaper-atual-vertical"}
# no GNOME (aberto por ~/.config/gnome-rice/wallpaper.py): mesmo seletor, escolhas separadas
if os.environ.get("WALLPAPER_SESSAO") == "gnome":
    WALLPAPER_SH = HOME / ".config/gnome-rice/wallpaper.py"
    ESTADO = HOME / ".cache/wallpaper-seletor-gnome.json"
    ATUAL = {o: HOME / ".local/state/wallpaper-gnome" / o for o in ("horizontal", "vertical")}
ONDE = [("horizontal", "󰍹  Horizontal"), ("vertical", "󰍹  Vertical"), ("ambos", "Ambos")]
FORMATOS = [("todos", "Todos os formatos"), ("paisagem", "Paisagem"), ("retrato", "Retrato")]


def monitor_focado():
    """(orientação, largura, altura) do monitor onde o Super+W foi apertado (já girado e com escala)."""
    try:
        mons = json.loads(subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True).stdout)
        m = next(m for m in mons if m.get("focused"))
        w, h = m["width"] / m["scale"], m["height"] / m["scale"]
        if m["transform"] % 2 == 1:
            w, h = h, w
        return ("vertical" if h > w else "horizontal"), int(w), int(h)
    except (ValueError, StopIteration, KeyError, OSError, ZeroDivisionError):
        return "horizontal", 1920, 1080

ORIGENS = [("todas", "Todas"), ("meus", "Meus"), ("catppuccin", "Catppuccin"), ("colecao", "dharmx"), ("wallhaven", "Wallhaven")]
NOMES_CORES = {
    "rosewater": "Rosewater", "flamingo": "Flamingo", "pink": "Rosa", "mauve": "Mauve", "red": "Vermelho",
    "maroon": "Maroon", "peach": "Pêssego", "yellow": "Amarelo", "green": "Verde", "teal": "Teal",
    "sky": "Céu", "sapphire": "Safira", "blue": "Azul", "lavender": "Lavanda", "escuro": "Escuro",
}


class Wall(GObject.Object):
    def __init__(self, rel, info):
        super().__init__()
        self.rel = rel
        self.info = info
        self.thumb = str(indexar.thumb_de(rel))
        self.nome = rel.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("-", " ").replace("_", " ")


def ler_estado():
    try:
        return json.loads(ESTADO.read_text())
    except (OSError, ValueError):
        return {}


class Seletor(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="seletor.wallpapers", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        e = ler_estado()
        self.cat = e.get("cat", "todas")
        self.cor = e.get("cor", "todas")
        self.origem = e.get("origem", "todas")
        self.formato = e.get("formato", "todos")
        self.onde, self.mon_w, self.mon_h = monitor_focado()
        self.busca = ""
        self._sinc = False
        self.atual = ""
        self.paleta = indexar.ler_paleta()
        try:
            self.destaque = (HOME / ".config/tema/destaque").read_text().strip()
        except OSError:
            self.destaque = "mauve"

    # ---------- interface ----------
    def do_activate(self):
        self.carregar_css()
        win = Gtk.ApplicationWindow(application=self, title="Papéis de parede")
        # cabe no monitor focado: no vertical fica mais estreita e bem mais alta
        alt_max = 860 if self.onde == "horizontal" else 1600
        win.set_default_size(min(1400, self.mon_w - 80), min(alt_max, self.mon_h - 120))
        self.win = win

        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        caixa.add_css_class("raiz")
        win.set_child(caixa)

        # linha 1: busca + origem + aleatório + contador
        topo = Gtk.Box(spacing=10)
        self.entrada = Gtk.SearchEntry(placeholder_text="buscar pelo nome…", hexpand=True)
        self.entrada.connect("search-changed", self.ao_buscar)
        topo.append(self.entrada)
        topo.append(self.grupo(ORIGENS, "origem", "chip"))
        aleatorio = Gtk.Button(label="\uf074  Aleatório")
        aleatorio.add_css_class("acao")
        aleatorio.set_tooltip_text("Aplica um aleatório entre os filtrados")
        aleatorio.connect("clicked", self.ao_aleatorio)
        topo.append(aleatorio)
        self.contador = Gtk.Label(css_classes=["contador"])
        topo.append(self.contador)
        caixa.append(topo)

        # linha 2: em qual monitor aplicar + formato da imagem
        linha_onde = Gtk.Box(spacing=10)
        linha_onde.append(Gtk.Label(label="Aplicar em", css_classes=["contador"]))
        linha_onde.append(self.grupo(ONDE, "onde", "chip"))
        linha_onde.append(self.grupo(FORMATOS, "formato", "chip"))
        caixa.append(linha_onde)

        # linha 3: categorias
        cats = [("todas", "Todas")] + [(c, indexar.NOMES[c]) for c in indexar.CATEGORIAS]
        caixa.append(self.grupo(cats, "cat", "chip"))

        # linha 4: cores
        cores = Gtk.Box(spacing=6)
        grupo_todas = Gtk.Box(css_classes=["grupo"])
        self.btn_cor_todas = Gtk.ToggleButton(label="Todas as cores", css_classes=["chip"])
        self.btn_cor_todas.connect("toggled", self.ao_cor, "todas")
        grupo_todas.append(self.btn_cor_todas)
        cores.append(grupo_todas)
        dest = Gtk.Button(label=f"󰏘  Combina com o destaque ({NOMES_CORES.get(self.destaque, self.destaque)})")
        dest.add_css_class("chip")
        dest.connect("clicked", lambda *_: self.escolher("cor", self.destaque))
        cores.append(dest)
        cores.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        self.botoes_cor = {}
        for nome in list(self.paleta) + ["escuro"]:
            b = Gtk.ToggleButton()
            b.add_css_class("bolinha")
            b.add_css_class(f"cor-{nome}")
            b.set_tooltip_text(NOMES_CORES.get(nome, nome))
            b.connect("toggled", self.ao_cor, nome)
            self.botoes_cor[nome] = b
            cores.append(b)
        caixa.append(cores)

        # grade
        self.loja = Gio.ListStore(item_type=Wall)
        self.filtro = Gtk.CustomFilter.new(self.passa)
        modelo = Gtk.FilterListModel(model=self.loja, filter=self.filtro)
        modelo.connect("items-changed", lambda *_: self.atualizar_contador())
        self.modelo = modelo
        fabrica = Gtk.SignalListItemFactory()
        fabrica.connect("setup", self.item_setup)
        fabrica.connect("bind", self.item_bind)
        grade = Gtk.GridView(model=Gtk.NoSelection(model=modelo), factory=fabrica,
                             min_columns=3, max_columns=6, single_click_activate=True)
        grade.connect("activate", self.ao_ativar)
        rolagem = Gtk.ScrolledWindow(child=grade, vexpand=True)
        caixa.append(rolagem)

        self.aviso = Gtk.Label(css_classes=["contador"])
        caixa.append(self.aviso)

        # teclado: Esc fecha, digitar vai pra busca
        teclas = Gtk.EventControllerKey()
        teclas.connect("key-pressed", self.ao_tecla)
        win.add_controller(teclas)
        self.entrada.set_key_capture_widget(win)

        self.sincronizar_botoes()
        win.present()
        self.carregar()

    def grupo(self, opcoes, campo, classe):
        """Botões de alternância ligados (só um ativo por vez)."""
        box = Gtk.Box(css_classes=["grupo"])
        primeiro = None
        setattr(self, f"botoes_{campo}", {})
        for valor, rotulo in opcoes:
            b = Gtk.ToggleButton(label=rotulo, css_classes=[classe])
            if primeiro:
                b.set_group(primeiro)
            else:
                primeiro = b
            b.connect("toggled", self.ao_grupo, campo, valor)
            getattr(self, f"botoes_{campo}")[valor] = b
            box.append(b)
        return box

    def item_setup(self, _f, item):
        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["cartao"])
        img = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        img.set_size_request(300, 169)
        caixa.append(img)
        item.set_child(caixa)

    def item_bind(self, _f, item):
        w = item.get_item()
        caixa = item.get_child()
        caixa.get_first_child().set_filename(w.thumb)
        i = w.info
        cores = ", ".join(NOMES_CORES.get(c, c) for c in i["cores"])
        caixa.set_tooltip_text(f"{w.rel}\n{i['w']}×{i['h']} · {indexar.NOMES[i['cat']]} · {cores}")
        if w.rel == self.atual:
            caixa.add_css_class("atual")
        else:
            caixa.remove_css_class("atual")

    # ---------- dados ----------
    def ler_atual(self):
        try:
            return str(ATUAL["vertical" if self.onde == "vertical" else "horizontal"].resolve()
                       .relative_to(indexar.DIR))
        except (OSError, ValueError):
            return ""

    def carregar(self):
        self.atual = self.ler_atual()
        try:
            idx = json.loads(indexar.INDEX.read_text())
        except (OSError, ValueError):
            idx = {}
        self.preencher(idx)
        # procura imagens novas em segundo plano
        threading.Thread(target=self.reindexar, daemon=True).start()

    def preencher(self, idx):
        itens = [Wall(r, i) for r, i in sorted(idx.items(), key=lambda kv: kv[0].lower())]
        self.loja.splice(0, self.loja.get_n_items(), itens)
        self.atualizar_contador()

    def reindexar(self):
        def prog(i, n):
            GLib.idle_add(self.aviso.set_text, f"Indexando imagens novas: {i}/{n}")
        idx, novos = indexar.indexar(progresso=prog)
        if novos:
            GLib.idle_add(self.preencher, idx)
        GLib.idle_add(self.aviso.set_visible, False)

    def passa(self, w):
        i = w.info
        if self.cat != "todas" and i["cat"] != self.cat:
            return False
        if self.cor != "todas" and self.cor not in i["cores"]:
            return False
        if self.origem != "todas" and i["origem"] != self.origem:
            return False
        if self.formato == "retrato" and i["h"] <= i["w"]:
            return False
        if self.formato == "paisagem" and i["h"] > i["w"]:
            return False
        if self.busca and self.busca not in w.rel.lower():
            return False
        return True

    def refiltrar(self):
        self.filtro.changed(Gtk.FilterChange.DIFFERENT)
        self.atualizar_contador()
        try:
            ESTADO.write_text(json.dumps({"cat": self.cat, "cor": self.cor, "origem": self.origem,
                                          "formato": self.formato}))
        except OSError:
            pass

    def atualizar_contador(self):
        self.contador.set_text(f"{self.modelo.get_n_items()} de {self.loja.get_n_items()}")

    # ---------- eventos ----------
    def sincronizar_botoes(self):
        """Marca os botões de acordo com os filtros atuais (sem disparar refiltragem)."""
        self._sinc = True
        for campo in ("cat", "origem", "onde", "formato"):
            b = getattr(self, f"botoes_{campo}").get(getattr(self, campo))
            if b:
                b.set_active(True)
        for nome, b in self.botoes_cor.items():
            b.set_active(nome == self.cor)
        self.btn_cor_todas.set_active(self.cor == "todas")
        self._sinc = False

    def ao_grupo(self, botao, campo, valor):
        if self._sinc or not botao.get_active():
            return
        setattr(self, campo, valor)
        if campo == "onde":  # muda qual miniatura aparece marcada como atual
            self.atual = self.ler_atual()
            n = self.loja.get_n_items()
            self.loja.items_changed(0, n, n)
            return
        self.refiltrar()

    def escolher(self, campo, valor):
        setattr(self, campo, valor)
        self.sincronizar_botoes()
        self.refiltrar()

    def ao_cor(self, botao, nome):
        if self._sinc:
            return
        # clicar na cor já ativa (ou em "todas") volta pra todas
        self.escolher("cor", nome if botao.get_active() and nome != "todas" else "todas")

    def ao_buscar(self, entrada):
        self.busca = entrada.get_text().strip().lower()
        self.refiltrar()

    def ao_tecla(self, _c, tecla, _code, _mod):
        if tecla == Gdk.KEY_Escape:
            self.quit()
            return True
        return False

    def aplicar(self, w):
        subprocess.Popen([str(WALLPAPER_SH), "--onde", self.onde, str(indexar.DIR / w.rel)], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.quit()

    def ao_ativar(self, _grade, pos):
        self.aplicar(self.modelo.get_item(pos))

    def ao_aleatorio(self, *_):
        n = self.modelo.get_n_items()
        if n:
            self.aplicar(self.modelo.get_item(random.randrange(n)))

    # ---------- visual ----------
    def carregar_css(self):
        p = self.paleta
        acc = p.get(self.destaque, "cba6f7")
        bolinhas = "\n".join(f".cor-{n} {{ background: #{h}; }}" for n, h in p.items())
        css = f"""
        @define-color accent #{acc};
        window {{ background: rgba(30, 30, 46, 0.92); color: #cdd6f4; }}
        .raiz {{ padding: 16px; font-family: "JetBrainsMono Nerd Font"; font-size: 13px; }}
        searchentry {{ background: #313244; border-radius: 10px; min-height: 34px; padding: 0 10px; }}
        searchentry:focus-within {{ box-shadow: 0 0 0 2px @accent; }}
        .grupo {{ background: #181825; border-radius: 12px; padding: 3px; }}
        .chip {{ background: transparent; border: none; box-shadow: none; color: #a6adc8;
                 border-radius: 9px; padding: 4px 12px; min-height: 26px; }}
        .chip:hover {{ background: #313244; color: #cdd6f4; }}
        .chip:checked {{ background: @accent; color: #11111b; font-weight: bold; }}
        .acao {{ background: #313244; color: #cdd6f4; border: none; border-radius: 10px; padding: 4px 14px; }}
        .acao:hover {{ background: @accent; color: #11111b; }}
        .contador {{ color: #7f849c; }}
        .bolinha {{ min-width: 24px; min-height: 24px; padding: 0; border-radius: 99px;
                    border: 2px solid transparent; box-shadow: none; }}
        .bolinha:hover {{ border-color: #6c7086; }}
        .bolinha:checked {{ border-color: #cdd6f4; box-shadow: 0 0 0 2px #11111b inset; }}
        .cor-escuro {{ background: linear-gradient(135deg, #11111b, #45475a); }}
        {bolinhas}
        gridview {{ background: transparent; }}
        gridview > child {{ padding: 6px; border-radius: 12px; background: transparent; }}
        gridview > child:hover {{ background: alpha(@accent, 0.18); }}
        .cartao picture {{ border-radius: 9px; }}
        .cartao.atual picture {{ outline: 3px solid @accent; outline-offset: -3px; }}
        """
        prov = Gtk.CssProvider()
        prov.load_from_string(css)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), prov,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_USER)


if __name__ == "__main__":
    Seletor().run([])
