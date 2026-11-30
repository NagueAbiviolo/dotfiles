#!/usr/bin/env python3
"""Baixa papéis de parede VERTICAIS do wallhaven.cc e recolore em Catppuccin Mocha.

    python3 verticais.py              baixa o que faltar (pode rodar de novo: pula o que já tem)
    python3 verticais.py --por 15     quantos por busca (padrão 10)
    python3 verticais.py --sem-cor    salva só o original, sem recolorir
    python3 verticais.py --limpar     reconfere as tags do que já foi baixado e apaga o que não passa

Recoloridos (os que o Super+W mostra): ~/Imagens/Wallpapers/vertical/<categoria>/
Originais:                            ~/Imagens/Wallpapers-originais/vertical/<categoria>/
Pra trocar o que é buscado, edite BUSCAS abaixo. SFW apenas (purity=100).
"""
import json
import math
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

HOME = Path.home()
DESTINO = HOME / "Imagens/Wallpapers/vertical"
ORIGINAIS = HOME / "Imagens/Wallpapers-originais/vertical"
HALD = HOME / ".cache/catppuccin-mocha-hald.png"
API = "https://wallhaven.cc/api/v1/search"
API_W = "https://wallhaven.cc/api/v1/w/"
UA = {"User-Agent": "wallpaper-fetcher/1.0"}
RATIO_MAX = 0.72  # 9:16 = 0.5625; acima disso o corte no monitor vertical fica grande

# categoria -> lista de (busca, categorias do wallhaven: 100 geral, 010 anime)
BUSCAS = {
    "anime": [("anime scenery", "010"), ("anime landscape", "010"), ("silhouette", "010"),
              ("anime sky", "010"), ("rain", "010"), ("night", "010")],
    "paisagem": [("landscape", "100"), ("mountains", "100"), ("fog", "100"), ("night sky", "100")],
    "natureza": [("forest", "100"), ("flowers dark", "100")],
    "cidade": [("city night", "110")],
    "espaco": [("space", "110")],
    "minimal": [("minimalism dark", "100")],
}

# ---------- filtro por tags (o "SFW" do wallhaven deixa passar muita pin-up) ----------
# qualquer tag com uma dessas PALAVRAS recusa a imagem
PROIBIDAS = set("""ecchi bikini bikinis lingerie underwear panties pantsu cleavage boobs breasts breast thighs thigh
thighhighs ass butt feet foot toes barefoot nude nudity nipples stockings pantyhose garter garters swimwear swimsuit
swimsuits legs leg sideboob underboob belly navel armpits miniskirt skirt shorts croptop bunny maid cosplay sexy
leotard bodysuit curvy lap lying kneeling bra topless waifu hips bust lips makeup dress model models
seductive bed bathing bath shower wet""".split())
# gente só passa se a imagem for silhueta
GENTE = set("women woman girl girls female waifus men man boy boys people person".split())


def tags_de(wid):
    req = urllib.request.Request(API_W + wid, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.load(r)["data"]
    time.sleep(1.4)  # limite da API: 45 req/min
    return [t["name"].lower() for t in d.get("tags", [])], d.get("purity")


def aprovada(tags, purity):
    if purity != "sfw":
        return False
    palavras = {w for t in tags for w in re.split(r"[^a-z]+", t) if w}
    if palavras & PROIBIDAS:
        return False
    if palavras & GENTE and "silhouette" not in tags:
        return False
    return True

# Catppuccin Mocha completo (neutros incluídos, pra sombra e fundo também puxarem pro tema)
MOCHA = """f5e0dc f2cdcd f5c2e7 cba6f7 f38ba8 eba0ac fab387 f9e2af a6e3a1 94e2d5 89dceb 74c7ec 89b4fa b4befe
cdd6f4 bac2de a6adc8 9399b2 7f849c 6c7086 585b70 45475a 313244 1e1e2e 181825 11111b""".split()


# ---------- recolorir ----------
def gerar_hald(nivel=8, sigma=38.0, luz=0.75):
    """Hald CLUT: cada cor vai pra média das cores Mocha pesada por distância (gaussiana),
    depois recupera parte da luminosidade original pra não achatar a imagem."""
    pal = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in MOCHA]
    neutro = [i >= 14 for i in range(len(pal))]  # text..crust
    # cor de entrada sem saturação (cinza/branco/preto) só pode ir pros neutros, senão o branco vira rosa
    n = nivel * nivel            # tons por canal
    lado = nivel ** 3            # imagem lado x lado
    k = 1 / (2 * sigma * sigma)
    lum = lambda r, g, b: 0.2126 * r + 0.7152 * g + 0.0722 * b
    dados = bytearray(lado * lado * 3)
    i = 0
    for bi in range(n):
        b = bi * 255 / (n - 1)
        for gi in range(n):
            g = gi * 255 / (n - 1)
            for ri in range(n):
                r = ri * 255 / (n - 1)
                sw = sr = sg = sb = 0.0
                croma = max(r, g, b) - min(r, g, b)
                peso_cor = min(1.0, max(0.0, (croma - 10) / 30))  # 0 no cinza, 1 em cor viva
                for j, (pr, pg, pb) in enumerate(pal):
                    w = math.exp(-((r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2) * k)
                    if not neutro[j]:
                        w *= peso_cor
                    sw += w; sr += w * pr; sg += w * pg; sb += w * pb
                if sw < 1e-12:  # longe de tudo: cor Mocha mais próxima
                    pr, pg, pb = min(pal, key=lambda p: (r - p[0]) ** 2 + (g - p[1]) ** 2 + (b - p[2]) ** 2)
                    sr, sg, sb, sw = pr, pg, pb, 1
                mr, mg, mb = sr / sw, sg / sw, sb / sw
                d = (lum(r, g, b) - lum(mr, mg, mb)) * luz
                dados[i:i + 3] = bytes(max(0, min(255, round(c + d))) for c in (mr, mg, mb))
                i += 3
    Image.frombytes("RGB", (lado, lado), bytes(dados)).save(HALD)


def recolorir(origem: Path, destino: Path):
    subprocess.run(["magick", str(origem), str(HALD), "-hald-clut", "-quality", "92", str(destino)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------- wallhaven ----------
VISTOS_BUSCA = set()


def buscar(q, cats, quantos):
    achados, pagina = [], 1
    while len(achados) < quantos and pagina <= 6:
        params = {"q": q, "categories": cats, "purity": "100", "ratios": "portrait",
                  "atleast": "1080x1920", "sorting": "favorites", "page": pagina}
        req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers=UA)
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
        for w in d["data"]:
            if len(achados) >= quantos:
                break
            if float(w["ratio"]) > RATIO_MAX or w["id"] in VISTOS_BUSCA:
                continue
            VISTOS_BUSCA.add(w["id"])
            ja_tem = any((DESTINO / c / f"wallhaven-{w['id']}.jpg").exists() for c in BUSCAS)
            if ja_tem or aprovada(*tags_de(w["id"])):
                achados.append(w)
        if pagina >= d["meta"]["last_page"]:
            break
        pagina += 1
        time.sleep(1.5)  # limite da API: 45 req/min
    return achados[:quantos]


def baixar(url, destino: Path):
    tmp = destino.with_suffix(destino.suffix + ".part")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        while bloco := r.read(1 << 16):
            f.write(bloco)
    with Image.open(tmp) as im:  # confere que é imagem mesmo
        im.verify()
    tmp.replace(destino)


def limpar():
    """Reconfere as tags do que já foi baixado; apaga (recolorido + original) o que não passa."""
    apagados = 0
    for arq in sorted(DESTINO.glob("*/wallhaven-*.jpg")):
        wid = arq.stem.removeprefix("wallhaven-")
        try:
            ok = aprovada(*tags_de(wid))
        except Exception as e:
            print(f"   {wid}: não consegui conferir ({e}), mantendo")
            continue
        if not ok:
            arq.unlink()
            for o in (ORIGINAIS / arq.parent.name).glob(f"wallhaven-{wid}.*"):
                o.unlink()
            apagados += 1
            print(f"   apagado {arq.parent.name}/{arq.name}", flush=True)
    print(f"{apagados} apagados.")


def main():
    if "--limpar" in sys.argv:
        return limpar()
    por = int(sys.argv[sys.argv.index("--por") + 1]) if "--por" in sys.argv else 10
    com_cor = "--sem-cor" not in sys.argv
    if com_cor and not HALD.exists():
        print("gerando a LUT Catppuccin (uma vez só)…", flush=True)
        gerar_hald()
    vistos, novos = set(), 0
    for cat, buscas in BUSCAS.items():
        (DESTINO / cat).mkdir(parents=True, exist_ok=True)
        (ORIGINAIS / cat).mkdir(parents=True, exist_ok=True)
        for q, cats in buscas:
            try:
                lista = buscar(q, cats, por)
            except Exception as e:
                print(f"[{cat}] '{q}': falhou a busca ({e})")
                continue
            print(f"[{cat}] '{q}': {len(lista)} encontrados", flush=True)
            for w in lista:
                if w["id"] in vistos:
                    continue
                vistos.add(w["id"])
                ext = Path(w["path"]).suffix.lower()
                orig = ORIGINAIS / cat / f"wallhaven-{w['id']}{ext}"
                final = DESTINO / cat / f"wallhaven-{w['id']}.jpg"
                if final.exists() and (orig.exists() or not com_cor):
                    continue
                try:
                    if not orig.exists():
                        baixar(w["path"], orig)
                        time.sleep(0.5)
                    if com_cor:
                        recolorir(orig, final)
                    else:
                        subprocess.run(["magick", str(orig), "-quality", "92", str(final)], check=True)
                    novos += 1
                except Exception as e:
                    print(f"   {w['id']}: erro ({e})")
            time.sleep(1.5)
    print(f"\n{novos} novos. Abra o Super+W e use o filtro Retrato (indexa sozinho).")


if __name__ == "__main__":
    main()
