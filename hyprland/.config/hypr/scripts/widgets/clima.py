"""Previsão do tempo pros widgets, via Open-Meteo (gratuito, sem conta/chave).

Só as coordenadas de clima.json são enviadas. Resultado em cache
(~/.cache/widgets-clima.json) pra aparecer na hora ao abrir e funcionar sem internet.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

PASTA = Path(__file__).parent
CONFIG = PASTA / "clima.json"
CACHE = Path.home() / ".cache/widgets-clima.json"
VALIDADE = 20 * 60   # segundos


def _i(cp):
    return chr(cp)


# ícones Nerd Font (família "weather") por código WMO: (descrição, dia, noite)
SOL, LUA = _i(0xE30D), _i(0xE32B)
NUVEM_DIA, NUVEM_NOITE, NUBLADO = _i(0xE302), _i(0xE37E), _i(0xE312)
NEBLINA, CHUVA, PANCADAS, NEVE = _i(0xE313), _i(0xE318), _i(0xE319), _i(0xE31A)
GAROA, TEMPESTADE_CHUVA, TEMPESTADE = _i(0xE31B), _i(0xE31C), _i(0xE31D)
NASCER, POR = _i(0xE34C), _i(0xE34D)
UMIDADE, VENTO, GOTA = _i(0xE373), _i(0xE34B), _i(0xE371)

CODIGOS = {
    0: ("Céu limpo", SOL, LUA),
    1: ("Poucas nuvens", NUVEM_DIA, NUVEM_NOITE),
    2: ("Parcialmente nublado", NUVEM_DIA, NUVEM_NOITE),
    3: ("Nublado", NUBLADO, NUBLADO),
    45: ("Neblina", NEBLINA, NEBLINA), 48: ("Neblina", NEBLINA, NEBLINA),
    51: ("Garoa fraca", GAROA, GAROA), 53: ("Garoa", GAROA, GAROA), 55: ("Garoa forte", GAROA, GAROA),
    56: ("Garoa congelante", GAROA, GAROA), 57: ("Garoa congelante", GAROA, GAROA),
    61: ("Chuva fraca", CHUVA, CHUVA), 63: ("Chuva", CHUVA, CHUVA), 65: ("Chuva forte", CHUVA, CHUVA),
    66: ("Chuva congelante", CHUVA, CHUVA), 67: ("Chuva congelante", CHUVA, CHUVA),
    71: ("Neve fraca", NEVE, NEVE), 73: ("Neve", NEVE, NEVE), 75: ("Neve forte", NEVE, NEVE), 77: ("Neve", NEVE, NEVE),
    80: ("Pancadas de chuva", PANCADAS, PANCADAS), 81: ("Pancadas de chuva", PANCADAS, PANCADAS),
    82: ("Pancadas fortes", PANCADAS, PANCADAS),
    85: ("Pancadas de neve", NEVE, NEVE), 86: ("Pancadas de neve", NEVE, NEVE),
    95: ("Tempestade", TEMPESTADE, TEMPESTADE),
    96: ("Tempestade com granizo", TEMPESTADE_CHUVA, TEMPESTADE_CHUVA),
    99: ("Tempestade com granizo", TEMPESTADE_CHUVA, TEMPESTADE_CHUVA),
}


def descrever(codigo, dia=True):
    desc, i_dia, i_noite = CODIGOS.get(int(codigo), ("—", NUBLADO, NUBLADO))
    return desc, (i_dia if dia else i_noite)


def config():
    if not CONFIG.exists():  # primeira vez: copie clima.exemplo.json pra clima.json e ponha sua cidade
        return json.loads((PASTA / "clima.exemplo.json").read_text())
    return json.loads(CONFIG.read_text())


def em_cache():
    """(dados, idade_em_segundos) ou (None, None)."""
    try:
        d = json.loads(CACHE.read_text())
        return d, time.time() - d["_baixado"]
    except (OSError, ValueError, KeyError):
        return None, None


def baixar():
    c = config()
    q = urllib.parse.urlencode({
        "latitude": c["latitude"], "longitude": c["longitude"], "timezone": c["timezone"],
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,is_day",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset",
        "forecast_days": 6,
    })
    req = urllib.request.Request(f"https://api.open-meteo.com/v1/forecast?{q}",
                                 headers={"User-Agent": "widgets-desktop"})
    with urllib.request.urlopen(req, timeout=15) as r:
        d = json.load(r)
    d["_baixado"] = time.time()
    d["_cidade"] = c["cidade"]
    tmp = CACHE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d))
    tmp.replace(CACHE)
    return d
