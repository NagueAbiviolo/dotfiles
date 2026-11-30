#!/usr/bin/env python3
"""Indexa ~/Imagens/Wallpapers: miniatura + categoria + cores Catppuccin de cada imagem.

Resultado em ~/.cache/wallpaper-index.json, usado pelo seletor (seletor.py / Super+W).
Só processa o que é novo ou mudou; rodar de novo é rápido.
    python3 indexar.py            indexa (mostra progresso)
    python3 indexar.py --refazer  reclassifica tudo (miniaturas existentes são reaproveitadas)
"""
import colorsys
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

HOME = Path.home()
DIR = HOME / "Imagens/Wallpapers"
THUMBS = HOME / ".cache/wallpaper-thumbs"
INDEX = HOME / ".cache/wallpaper-index.json"
PALETA = HOME / ".config/tema/paleta"
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
TAM_THUMB = (400, 225)

# ---------- categorias ----------
CATEGORIAS = ["paisagem", "natureza", "anime", "cidade", "espaco", "arte", "minimal", "outros"]
NOMES = {"espaco": "Espaço", "paisagem": "Paisagem", "natureza": "Natureza", "anime": "Anime", "cidade": "Cidade",
         "arte": "Arte", "minimal": "Minimal", "outros": "Outros"}

# pastas do dharmx/walls e do catppuccin-wallpapers -> categoria
PASTAS = {
    "paisagem": "mountain aerial cold calm fogsmoke landscapes",
    "natureza": "nature flowers cherry fauna",
    "anime": "anime manga evangelion girl boccha chillop m-26.jp",
    "cidade": "architecture interior industrial outrun apocalypse decay stalenhag",
    "arte": "painting digital apeiros jackb dreamcore weirdcore lightbulb paper basalt radium halloween",
    "minimal": "minimal centered abstract geometry poly tile wave waves monochrome retro pixel "
               "mandelbrot minimalistic gradients solids patterns dithered flatppuccin os",
}
PASTA_CAT = {p: c for c, ps in PASTAS.items() for p in ps.split()}

# palavras no nome do arquivo (pra quem não está numa pasta com categoria)
PALAVRAS = {  # a ordem importa: a primeira que casar vence
    "espaco": r"space|espaco|planet|galax|astronaut|black-hole|jupiter|rocket|satellite|eclipse|nebula|cosmo|dark-star|puffy-stars",
    "anime": r"anime|garota|girl|waifu|manga|evangelion|chainsaw|naruto|ghibli|totoro|frieren|lofi|chillop|koishi|touhou|isekai|kusuriya|majo|maji-no|mushishi|link-click|fumo",
    "cidade": r"cidade|city|toquio|tokyo|street|rua|estrada|road|building|predio|neon|cyber|torre|tower|train|trem|subway|loja|shop|room|quarto|village|cabin|cottage|house|home|kitchen|alley|harbor|market|temple|castle|rooftop|bus|car\b|car-|platform|laundry|basement|ruins|pompeii|moscow|venice|bridge|lighthouse|stall|trolley|food-truck",
    "natureza": r"flor|flower|cerejeira|cherry|sakura|arvore|tree|galho|leaf|folha|bird|cat\b|cat_|gato|kitty|animal|fox|raposa|plant|berr|fruit|orange|kiwi|fish|koi|jellyfish|coral|underwater|deer|dino|droplet|rosa-|rosas|hortensia|lirio|pine",
    "paisagem": r"montanha|mountain|lua|moon|mar\b|sea|ocean|praia|beach|lago|lake|ceu|sky|sunset|por-do-sol|landscape|paisagem|island|ilha|evening|night|noite|nuvem|cloud|hill|valley|vale|forest|floresta|forrest|deserto|desert|snow|neve|field|campo|horizon|cliff|clearing|glade|prairie|storm|south-pole|serenity|bluehour|misty|entardecer",
    "minimal": r"minimal|abstract|gradient|solid|pattern|wave|geometr|flat|line|logo|swirl",
}


def categoria(rel: str) -> str:
    partes = rel.split("/")
    for p in partes[:-1]:
        if p in PASTA_CAT:
            return PASTA_CAT[p]
        if p in CATEGORIAS:  # vertical/anime, vertical/paisagem...
            return p
    nome = partes[-1].lower()
    for cat, rx in PALAVRAS.items():
        if re.search(rx, nome):
            return cat
    return "outros"


def origem(rel: str) -> str:
    if rel.startswith("colecao/catppuccin"):
        return "catppuccin"
    if rel.startswith("colecao/"):
        return "colecao"
    if rel.startswith("vertical/"):
        return "wallhaven"  # baixados pelo verticais.py
    return "meus"  # o que já estava na pasta antes


# ---------- cores ----------
def ler_paleta():
    cores = {}
    for linha in PALETA.read_text().splitlines():
        m = re.match(r"^(\w+)\s+([0-9a-f]{6})", linha)
        if m:
            cores[m[1]] = m[2]
    return cores


def hsv(hexa):
    r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hsv(r, g, b)


def cores_da_imagem(img: Image.Image, paleta_hsv: dict) -> list:
    """Até 2 cores Catppuccin dominantes; 'escuro' se a imagem é quase toda neutra/escura."""
    peq = img.convert("RGB").resize((96, 54))
    q = peq.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    contagem = sorted(q.getcolors(), reverse=True)
    total = sum(n for n, _ in contagem)
    pesos, neutro = {}, 0
    for n, idx in contagem:
        r, g, b = (c / 255 for c in pal[idx * 3: idx * 3 + 3])
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        if s < 0.25 or v < 0.30:  # tons de fundo (base/surface do Catppuccin, cinzas, pretos)
            neutro += n
            continue
        melhor, dist = None, 9
        for nome, (ah, as_, av) in paleta_hsv.items():
            dh = abs(h - ah)
            dh = min(dh, 1 - dh) * 2              # 0..1
            d = dh * 3 + abs(s - as_) * 0.6 + abs(v - av) * 0.3
            if d < dist:
                melhor, dist = nome, d
        pesos[melhor] = pesos.get(melhor, 0) + n * (0.5 + s)  # cor mais viva pesa mais
    vivo = total - neutro
    escuro = ["escuro"] if neutro / total > 0.8 else []
    if not pesos or vivo / total < 0.04:  # cor só em detalhes minúsculos não conta
        return ["escuro"]
    ordem = sorted(pesos.items(), key=lambda kv: -kv[1])
    topo = ordem[0][1]
    return escuro + [n for n, p in ordem[:2] if p >= topo * 0.45]


# ---------- miniatura ----------
def thumb_de(rel: str) -> Path:
    return THUMBS / (rel.replace("/", "__") + ".png")


def processar(args):
    rel, paleta_hsv = args
    origem_arq = DIR / rel
    t = thumb_de(rel)
    tamanho = None
    try:
        if t.exists() and t.stat().st_mtime >= origem_arq.stat().st_mtime:
            mini = Image.open(t)
            mini.load()
        else:
            img = Image.open(origem_arq)
            tamanho = img.size  # antes do draft, que reduz o tamanho
            img.draft("RGB", (TAM_THUMB[0] * 2, TAM_THUMB[1] * 2))  # JPEG grande decodifica reduzido
            img.seek(0)
            mini = ImageOps.fit(img.convert("RGB"), TAM_THUMB, Image.Resampling.LANCZOS)
            mini.save(t, optimize=True)
        cores = cores_da_imagem(mini, paleta_hsv)
        if tamanho is None:
            with Image.open(origem_arq) as im:  # só lê o cabeçalho
                tamanho = im.size
        largura, altura = tamanho
        return rel, {"cat": categoria(rel), "origem": origem(rel), "cores": cores,
                     "w": largura, "h": altura, "mtime": int(origem_arq.stat().st_mtime)}
    except Exception as e:  # imagem corrompida etc.
        return rel, {"erro": str(e)}


def listar():
    for raiz, _, arqs in os.walk(DIR):
        for a in arqs:
            if Path(a).suffix.lower() in EXTS:
                yield str(Path(raiz, a).relative_to(DIR))


def indexar(refazer=False, progresso=None):
    THUMBS.mkdir(parents=True, exist_ok=True)
    try:
        idx = {} if refazer else json.loads(INDEX.read_text())
    except (OSError, ValueError):
        idx = {}
    paleta_hsv = {n: hsv(h) for n, h in ler_paleta().items()}
    arquivos = sorted(listar())
    existe = set(arquivos)
    idx = {k: v for k, v in idx.items() if k in existe}  # apagados somem do índice
    fazer = [r for r in arquivos
             if r not in idx or idx[r].get("mtime") != int((DIR / r).stat().st_mtime)]
    if fazer:
        with ProcessPoolExecutor() as ex:
            for i, (rel, info) in enumerate(ex.map(processar, [(r, paleta_hsv) for r in fazer], chunksize=8), 1):
                if "erro" not in info:
                    idx[rel] = info
                if progresso:
                    progresso(i, len(fazer))
        tmp = INDEX.with_suffix(".tmp")
        tmp.write_text(json.dumps(idx, ensure_ascii=False))
        tmp.replace(INDEX)
    return idx, len(fazer)


if __name__ == "__main__":
    def mostrar(i, n):
        if i == n or i % 25 == 0:
            print(f"\r{i}/{n}", end="", flush=True)
    idx, novos = indexar("--refazer" in sys.argv, mostrar)
    print(f"\n{len(idx)} imagens no índice ({novos} processadas agora)")
