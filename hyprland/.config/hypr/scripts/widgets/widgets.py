#!/usr/bin/env python3
"""Widgets de área de trabalho no monitor em pé (VIE ATHEN, HDMI-A-1).

Ficam na camada "bottom" do Wayland: por cima do papel de parede, por baixo das janelas.
Relógio + data, música tocando (MPRIS/playerctl, com capa e controles), clima e
sistema (CPU/temperatura, GPU, RAM, disco, rede). Cor de destaque segue ~/.config/tema/destaque.

Rodar via widgets.sh (precisa do LD_PRELOAD do gtk4-layer-shell).
"""
import os
import re
import threading
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
gi.require_version("Playerctl", "2.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango, Playerctl  # noqa: E402
from gi.repository import Gtk4LayerShell as Layer  # noqa: E402

import clima  # noqa: E402  (mesma pasta)

HOME = Path.home()
TEMA = HOME / ".config/tema"
MONITOR_MODELO = "ATHEN"          # parte do modelo do monitor em pé
LARGURA = 820
MODO = HOME / ".cache/widgets-modo"   # "completo" ou "minimo" (widgets.sh --toggle alterna)

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]

# ícones Nerd Font como escapes (não se perdem ao editar)
I_PREV, I_PLAY, I_PAUSE, I_NEXT = "\U000f04ae", "\U000f040a", "\U000f03e4", "\U000f04ad"
I_MUSICA = "\U000f075a"
I_CPU, I_GPU, I_RAM, I_DISCO, I_REDE = "", "\U000f08ae", "\U000f035b", "\U000f02ca", "\U000f06f3"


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


def hwmon(nome):
    for h in Path("/sys/class/hwmon").iterdir():
        if ler(h / "name") == nome:
            return h
    return None


def fmt_bytes(n):
    for u in ("B", "K", "M", "G"):
        if n < 1024:
            return f"{n:.0f}{u}" if u in ("B", "K") else f"{n:.1f}{u}"
        n /= 1024
    return f"{n:.1f}T"


class Barra(Gtk.Box):
    """Linha de sistema: ícone, nome, barra de nível e valor."""

    def __init__(self, icone, nome):
        super().__init__(spacing=12, css_classes=["linha"])
        self.append(Gtk.Label(label=icone, css_classes=["icone"], width_chars=2))
        self.append(Gtk.Label(label=nome, css_classes=["rotulo"], xalign=0, width_chars=7))
        self.nivel = Gtk.LevelBar(min_value=0, max_value=1, hexpand=True, valign=Gtk.Align.CENTER)
        self.nivel.remove_offset_value(Gtk.LEVEL_BAR_OFFSET_LOW)
        self.nivel.remove_offset_value(Gtk.LEVEL_BAR_OFFSET_HIGH)
        self.nivel.remove_offset_value(Gtk.LEVEL_BAR_OFFSET_FULL)
        self.append(self.nivel)
        self.valor = Gtk.Label(css_classes=["valor"], xalign=1, width_chars=16)
        self.append(self.valor)

    def set(self, fracao, texto):
        fracao = max(0.0, min(1.0, fracao))
        self.nivel.set_value(fracao)
        for c in ("alto", "critico"):
            self.nivel.remove_css_class(c)
        if fracao > 0.9:
            self.nivel.add_css_class("critico")
        elif fracao > 0.7:
            self.nivel.add_css_class("alto")
        self.valor.set_text(texto)


class Widgets(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="widgets.desktop", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.cpu_ant = None
        self.rede_ant = None
        self.player = None
        self.k10 = hwmon("k10temp")
        self.amdgpu = hwmon("amdgpu")
        self.gpu_dev = self.amdgpu / "device" if self.amdgpu else None

    # ---------- janela ----------
    def do_activate(self):
        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.aplicar_css()
        # troca de cor de destaque (tema.sh) → recarrega o CSS
        self.mon_tema = Gio.File.new_for_path(str(TEMA / "destaque")).monitor_file(Gio.FileMonitorFlags.NONE, None)
        self.mon_tema.connect("changed", lambda *_: GLib.timeout_add(300, self.aplicar_css))

        win = Gtk.ApplicationWindow(application=self, title="widgets")
        Layer.init_for_window(win)
        Layer.set_namespace(win, "widgets")
        Layer.set_layer(win, Layer.Layer.BOTTOM)
        # sem âncora = centralizado no monitor
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
        Layer.set_exclusive_zone(win, -1)   # não empurra janelas nem a barra
        mon = self.achar_monitor()
        if mon:
            Layer.set_monitor(win, mon)
        win.add_css_class("widgets")

        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22, width_request=LARGURA)
        win.set_child(col)
        col.append(self.montar_relogio())
        col.append(self.montar_player())
        # clima + sistema só no modo completo; no mínimo fica relógio + música
        self.extras = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22)
        self.extras.append(self.montar_clima())
        self.extras.append(self.montar_sistema())
        col.append(self.extras)
        self.aplicar_modo()
        self.mon_modo = Gio.File.new_for_path(str(MODO)).monitor_file(Gio.FileMonitorFlags.NONE, None)
        self.mon_modo.connect("changed", lambda *_: GLib.timeout_add(100, self.aplicar_modo))

        win.present()
        self.tick_relogio()
        self.tick_sistema()
        GLib.timeout_add_seconds(1, self.tick_relogio)
        GLib.timeout_add_seconds(2, self.tick_sistema)
        self.iniciar_player()
        self.tick_clima()
        GLib.timeout_add_seconds(60, self.tick_clima)

    def aplicar_modo(self):
        try:
            modo = MODO.read_text().strip()
        except OSError:
            modo = "minimo"
        self.extras.set_visible(modo == "completo")
        return False

    def achar_monitor(self):
        ms = Gdk.Display.get_default().get_monitors()
        for i in range(ms.get_n_items()):
            m = ms.get_item(i)
            if MONITOR_MODELO in (m.get_model() or "") + (m.get_description() or ""):
                return m
        return None

    def cartao(self, titulo=None):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, css_classes=["cartao"])
        if titulo:
            c.append(Gtk.Label(label=titulo, xalign=0, css_classes=["titulo"]))
        return c

    # ---------- relógio ----------
    def montar_relogio(self):
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0, css_classes=["relogio"])
        self.hora = Gtk.Label(css_classes=["hora"])
        self.data = Gtk.Label(css_classes=["data"])
        b.append(self.hora)
        b.append(self.data)
        return b

    def tick_relogio(self):
        t = time.localtime()
        self.hora.set_markup(f"{t.tm_hour:02d}<span alpha='60%'>:</span>{t.tm_min:02d}")
        self.data.set_text(f"{DIAS[t.tm_wday].capitalize()}, {t.tm_mday} de {MESES[t.tm_mon - 1]}")
        return True

    # ---------- clima ----------
    def montar_clima(self):
        c = self.cartao()
        c.add_css_class("clima")
        topo = Gtk.Box(spacing=18)
        self.c_icone = Gtk.Label(css_classes=["c-icone"], width_chars=2)
        self.c_temp = Gtk.Label(css_classes=["c-temp"])
        topo.append(self.c_icone)
        topo.append(self.c_temp)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER, hexpand=True)
        self.c_desc = Gtk.Label(xalign=0, css_classes=["c-desc"])
        self.c_det = Gtk.Label(xalign=0, css_classes=["c-det"])
        self.c_local = Gtk.Label(xalign=0, css_classes=["c-local"])
        for w in (self.c_desc, self.c_det, self.c_local):
            info.append(w)
        topo.append(info)
        c.append(topo)
        self.c_dias = Gtk.Box(homogeneous=True, css_classes=["c-dias"])
        c.append(self.c_dias)
        self.cartao_clima = c
        c.set_visible(False)
        return c

    def tick_clima(self):
        dados, idade = clima.em_cache()
        if dados:
            self.mostrar_clima(dados)
        if (idade is None or idade > clima.VALIDADE) and not getattr(self, "_baixando", False):
            self._baixando = True
            threading.Thread(target=self._baixar_clima, daemon=True).start()
        return True

    def _baixar_clima(self):
        try:
            d = clima.baixar()
            GLib.idle_add(self.mostrar_clima, d)
        except Exception as e:  # sem internet etc.: fica o cache
            print("clima:", e, flush=True)
        finally:
            self._baixando = False

    def mostrar_clima(self, d):
        a, dia = d["current"], d["daily"]
        desc, icone = clima.descrever(a["weather_code"], a["is_day"])
        self.c_icone.set_text(icone)
        self.c_temp.set_text(f"{a['temperature_2m']:.0f}°")
        self.c_desc.set_text(desc)
        self.c_det.set_text(f"Sensação {a['apparent_temperature']:.0f}°   {clima.UMIDADE} {a['relative_humidity_2m']}%"
                            f"   {clima.VENTO} {a['wind_speed_10m']:.0f} km/h")
        self.c_local.set_text(f"{d.get('_cidade', '')}   {clima.NASCER} {dia['sunrise'][0][-5:]}"
                              f"   {clima.POR} {dia['sunset'][0][-5:]}")
        while (f := self.c_dias.get_first_child()):
            self.c_dias.remove(f)
        abrev = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
        for i in range(min(5, len(dia["time"]))):
            t = time.strptime(dia["time"][i], "%Y-%m-%d")
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=["c-dia"])
            if i == 0:
                col.add_css_class("hoje")
            col.append(Gtk.Label(label="Hoje" if i == 0 else abrev[t.tm_wday], css_classes=["c-dia-nome"]))
            d_desc, d_icone = clima.descrever(dia["weather_code"][i])
            ic = Gtk.Label(label=d_icone, css_classes=["c-dia-icone"])
            ic.set_tooltip_text(d_desc)
            col.append(ic)
            col.append(Gtk.Label(use_markup=True, css_classes=["c-dia-temp"],
                                 label=f"<b>{dia['temperature_2m_max'][i]:.0f}°</b>  "
                                       f"<span alpha='55%'>{dia['temperature_2m_min'][i]:.0f}°</span>"))
            chuva = dia["precipitation_probability_max"][i]
            col.append(Gtk.Label(label=f"{clima.GOTA} {chuva}%" if chuva is not None else "",
                                 css_classes=["c-dia-chuva"]))
            self.c_dias.append(col)
        self.cartao_clima.set_visible(True)
        return False

    # ---------- player ----------
    def montar_player(self):
        c = self.cartao()
        c.add_css_class("player")
        linha = Gtk.Box(spacing=20)
        self.capa = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, css_classes=["capa"])
        self.capa.set_size_request(140, 140)
        self.capa_vazia = Gtk.Label(label=I_MUSICA, css_classes=["capa", "capa-vazia"])
        self.capa_vazia.set_size_request(140, 140)
        self.capa_pilha = Gtk.Stack()
        self.capa_pilha.add_named(self.capa, "img")
        self.capa_pilha.add_named(self.capa_vazia, "vazia")
        linha.append(self.capa_pilha)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True, valign=Gtk.Align.CENTER)
        self.musica = Gtk.Label(xalign=0, css_classes=["musica"], ellipsize=Pango.EllipsizeMode.END)
        self.artista = Gtk.Label(xalign=0, css_classes=["artista"], ellipsize=Pango.EllipsizeMode.END)
        info.append(self.musica)
        info.append(self.artista)
        self.progresso = Gtk.ProgressBar(css_classes=["progresso"])
        info.append(self.progresso)
        tempos = Gtk.Box()
        self.t_atual = Gtk.Label(css_classes=["tempo"], xalign=0, hexpand=True)
        self.t_total = Gtk.Label(css_classes=["tempo"], xalign=1)
        tempos.append(self.t_atual)
        tempos.append(self.t_total)
        info.append(tempos)

        botoes = Gtk.Box(spacing=14, halign=Gtk.Align.CENTER)
        for icone, acao in ((I_PREV, "previous"), (None, "play_pause"), (I_NEXT, "next")):
            b = Gtk.Button(css_classes=["controle"])
            if acao == "play_pause":
                b.add_css_class("principal")
                self.btn_play = b
                b.set_label(I_PLAY)
            else:
                b.set_label(icone)
            b.connect("clicked", self.ao_controle, acao)
            botoes.append(b)
        info.append(botoes)
        linha.append(info)
        c.append(linha)
        self.cartao_player = c
        return c

    def iniciar_player(self):
        self.gerente = Playerctl.PlayerManager()
        self.gerente.connect("name-appeared", lambda _m, nome: self.conectar(nome))
        self.gerente.connect("player-vanished", lambda *_: GLib.timeout_add(200, self.escolher_player))
        for nome in self.gerente.props.player_names:
            self.conectar(nome)
        self.escolher_player()
        GLib.timeout_add_seconds(1, self.tick_player)

    def conectar(self, nome):
        p = Playerctl.Player.new_from_name(nome)
        p.connect("metadata", lambda *_: self.atualizar_player())
        p.connect("playback-status", lambda *_: (self.escolher_player(), self.atualizar_player()))
        self.gerente.manage_player(p)
        self.escolher_player()

    def escolher_player(self):
        """Prefere o player que está tocando."""
        ps = list(self.gerente.props.players)
        tocando = [p for p in ps if p.props.playback_status == Playerctl.PlaybackStatus.PLAYING]
        self.player = (tocando or ps or [None])[0]
        self.atualizar_player()
        return False

    def atualizar_player(self):
        p = self.player
        if not p:
            self.cartao_player.set_visible(False)
            return
        self.cartao_player.set_visible(True)
        try:
            titulo = p.get_title() or "—"
            artista = p.get_artist() or ""
            meta = p.props.metadata
            arte = meta.lookup_value("mpris:artUrl", None) if meta else None
        except GLib.Error:
            return
        self.musica.set_text(titulo)
        self.artista.set_text(artista)
        self.btn_play.set_label(I_PAUSE if p.props.playback_status == Playerctl.PlaybackStatus.PLAYING else I_PLAY)
        url = arte.get_string() if arte else ""
        caminho = unquote(urlparse(url).path) if url.startswith("file://") else ""
        if caminho and os.path.exists(caminho):
            self.capa.set_filename(caminho)
            self.capa_pilha.set_visible_child_name("img")
        else:
            self.capa_pilha.set_visible_child_name("vazia")

    def tick_player(self):
        p = self.player
        if p:
            try:
                meta = p.props.metadata
                dur = meta.lookup_value("mpris:length", None) if meta else None
                total = dur.unpack() / 1e6 if dur else 0
                pos = p.get_position() / 1e6
            except (GLib.Error, TypeError, ValueError):
                total = pos = 0
            mmss = lambda s: f"{int(s) // 60}:{int(s) % 60:02d}"  # noqa: E731
            self.progresso.set_fraction(pos / total if total else 0)
            self.t_atual.set_text(mmss(pos) if total else "")
            self.t_total.set_text(mmss(total) if total else "")
        return True

    def ao_controle(self, _b, acao):
        if self.player:
            try:
                getattr(self.player, acao)()
            except GLib.Error:
                pass

    # ---------- sistema ----------
    def montar_sistema(self):
        c = self.cartao("Sistema")
        self.b_cpu = Barra(I_CPU, "CPU")
        self.b_gpu = Barra(I_GPU, "GPU")
        self.b_ram = Barra(I_RAM, "Memória")
        self.b_disco = Barra(I_DISCO, "Disco")
        for b in (self.b_cpu, self.b_gpu, self.b_ram, self.b_disco):
            c.append(b)
        rede = Gtk.Box(spacing=12, css_classes=["linha"])
        rede.append(Gtk.Label(label=I_REDE, css_classes=["icone"], width_chars=2))
        rede.append(Gtk.Label(label="Rede", css_classes=["rotulo"], xalign=0, width_chars=7))
        self.l_rede = Gtk.Label(css_classes=["valor"], xalign=1, hexpand=True)
        rede.append(self.l_rede)
        c.append(rede)
        return c

    def tick_sistema(self):
        # CPU: uso pelo /proc/stat + temperatura Tctl do k10temp
        campos = list(map(int, ler("/proc/stat").splitlines()[0].split()[1:]))
        ocioso, total = campos[3] + campos[4], sum(campos)
        uso = 0.0
        if self.cpu_ant:
            dt = total - self.cpu_ant[1]
            uso = 1 - (ocioso - self.cpu_ant[0]) / dt if dt else 0
        self.cpu_ant = (ocioso, total)
        temp = int(ler(self.k10 / "temp1_input", "0")) / 1000 if self.k10 else 0
        self.b_cpu.set(uso, f"{uso * 100:4.0f}%  {temp:.0f}°C")

        # GPU (amdgpu): uso + VRAM + temperatura
        if self.gpu_dev:
            g = int(ler(self.gpu_dev / "gpu_busy_percent", "0")) / 100
            vram = int(ler(self.gpu_dev / "mem_info_vram_used", "0"))
            gt = int(ler(self.amdgpu / "temp1_input", "0")) / 1000
            self.b_gpu.set(g, f"{g * 100:4.0f}%  {gt:.0f}°C  {fmt_bytes(vram)}")

        # RAM
        mem = dict(re.findall(r"^(\w+):\s+(\d+)", ler("/proc/meminfo"), re.M))
        tot, disp = int(mem["MemTotal"]) * 1024, int(mem["MemAvailable"]) * 1024
        self.b_ram.set((tot - disp) / tot, f"{fmt_bytes(tot - disp)} / {fmt_bytes(tot)}")

        # disco da /home
        st = os.statvfs(str(HOME))
        dtot, dliv = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
        self.b_disco.set((dtot - dliv) / dtot, f"{fmt_bytes(dtot - dliv)} / {fmt_bytes(dtot)}")

        # rede: soma das interfaces físicas (sem lo/docker/veth/podman)
        rx = tx = 0
        for linha in ler("/proc/net/dev").splitlines()[2:]:
            nome, dados = linha.split(":", 1)
            nome = nome.strip()
            if nome == "lo" or nome.startswith(("docker", "veth", "br-", "podman", "virbr", "tun")):
                continue
            d = dados.split()
            rx, tx = rx + int(d[0]), tx + int(d[8])
        agora = time.monotonic()
        if self.rede_ant:
            dt = agora - self.rede_ant[2]
            self.l_rede.set_text(f" {fmt_bytes((rx - self.rede_ant[0]) / dt)}/s   "
                                 f" {fmt_bytes((tx - self.rede_ant[1]) / dt)}/s")
        self.rede_ant = (rx, tx, agora)
        return True

    # ---------- visual ----------
    def aplicar_css(self):
        acc = destaque()
        self.css.load_from_string(f"""
        @define-color accent #{acc};
        @define-color base #1e1e2e; @define-color mantle #181825; @define-color surface0 #313244;
        @define-color surface1 #45475a; @define-color text #cdd6f4; @define-color subtext #a6adc8;
        @define-color overlay #7f849c;
        window.widgets {{ background: transparent; font-family: "Maple Mono NF", "JetBrainsMono Nerd Font"; color: @text; }}
        .relogio {{ margin-bottom: 10px; }}
        .hora {{ font-size: 150px; font-weight: 800; color: @text; letter-spacing: -4px;
                 text-shadow: 0 4px 24px alpha(black, 0.45); }}
        .data {{ font-size: 28px; font-weight: bold; color: @accent; font-style: italic;
                 text-shadow: 0 1px 3px alpha(black, 0.8), 0 2px 14px alpha(black, 0.6); }}
        /* cartões leves e sem blur (o papel de parede aparece); sombra no texto pra ler em fundo claro */
        .cartao {{ background: alpha(@base, 0.34); border: 1px solid alpha(@surface1, 0.4);
                   border-radius: 22px; padding: 22px 26px; }}
        .cartao label {{ text-shadow: 0 1px 3px alpha(black, 0.65); }}
        .titulo {{ font-size: 15px; font-weight: bold; color: @accent; letter-spacing: 2px; }}
        /* player */
        .capa {{ border-radius: 16px; }}
        .capa-vazia {{ background: @surface0; color: @accent; font-size: 56px; }}
        .musica {{ font-size: 24px; font-weight: bold; }}
        .artista {{ font-size: 17px; color: @subtext; font-style: italic; }}
        progressbar.progresso trough {{ min-height: 6px; border-radius: 99px; background: @surface0; }}
        progressbar.progresso progress {{ min-height: 6px; border-radius: 99px; background: @accent; }}
        .tempo {{ font-size: 13px; color: @overlay; }}
        button.controle {{ background: transparent; border: none; box-shadow: none; color: @text;
                           font-size: 24px; min-width: 46px; min-height: 46px; border-radius: 99px; padding: 0; }}
        button.controle:hover {{ background: alpha(@accent, 0.2); color: @accent; }}
        button.controle.principal {{ background: @accent; color: @base; font-size: 26px; min-width: 56px; min-height: 56px; }}
        button.controle.principal:hover {{ background: shade(@accent, 1.1); color: @base; }}
        /* clima */
        .c-icone {{ font-size: 64px; color: @accent; }}
        .c-temp {{ font-size: 64px; font-weight: 800; letter-spacing: -2px; }}
        .c-desc {{ font-size: 22px; font-weight: bold; }}
        .c-det, .c-local {{ font-size: 15px; color: @subtext; }}
        .c-local {{ color: @overlay; font-style: italic; }}
        .c-dias {{ margin-top: 10px; padding-top: 14px; border-top: 1px solid alpha(@surface1, 0.7); }}
        .c-dia {{ padding: 8px 0; border-radius: 14px; }}
        .c-dia.hoje {{ background: alpha(@accent, 0.14); }}
        .c-dia-nome {{ color: @subtext; font-size: 14px; }}
        .c-dia.hoje .c-dia-nome {{ color: @accent; font-weight: bold; }}
        .c-dia-icone {{ font-size: 30px; color: @text; }}
        .c-dia-temp {{ font-size: 15px; }}
        .c-dia-chuva {{ font-size: 13px; color: #89b4fa; }}
        /* sistema */
        .linha {{ min-height: 34px; }}
        .icone {{ color: @accent; font-size: 20px; }}
        .rotulo {{ color: @subtext; font-size: 16px; }}
        .valor {{ font-size: 16px; font-feature-settings: "tnum"; }}
        levelbar trough {{ min-height: 8px; border-radius: 99px; background: @surface0; border: none; padding: 0; }}
        levelbar block {{ min-height: 8px; border-radius: 99px; border: none; }}
        levelbar block.filled {{ background: @accent; }}
        levelbar.alto block.filled {{ background: #fab387; }}
        levelbar.critico block.filled {{ background: #f38ba8; }}
        levelbar block.empty {{ background: transparent; }}
        """)
        return False


if __name__ == "__main__":
    Widgets().run([])
