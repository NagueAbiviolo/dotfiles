#!/usr/bin/env python3
"""Cor do teclado Basike Ba-KEY391 (receptor 2.4 GHz 258a:0150, protocolo CDev3632 / report 0x13).
Uso: teclado-rgb.py RRGGBB   -> todas as teclas nessa cor, modo Self-define (efeito 21).
Protocolo: github.com/sazedur-siam/web-driver-mk75 (src/protocol/wireless). Backup do perfil original:
~/.config/tema/rgb/teclado-perfil-original.bin"""
import os, sys, glob, select, time
RID = 0x13

def achar():
    for h in sorted(glob.glob('/sys/class/hidraw/hidraw*')):
        ue = open(h + '/device/uevent').read().upper()
        if ('258A:00000150' in ue or '258A:0000019D' in ue) and b'\x85\x13' in open(h + '/device/report_descriptor', 'rb').read():
            return '/dev/' + os.path.basename(h)

def pacote(cmd, total, idx, sub, data):
    b = bytearray(19); b[0], b[1], b[2] = cmd, total, idx; b[3] = ((sub & 15) << 4) | len(data)
    b[4:4 + len(data)] = data; b[18] = (RID + sum(b[:18])) & 0xff
    return bytes([RID]) + bytes(b)

def limpar(fd):
    while select.select([fd], [], [], 0)[0]: os.read(fd, 64)

def esperar(fd, cmd, idx, ms):
    fim = time.time() + ms / 1000
    while time.time() < fim:
        if select.select([fd], [], [], 0.05)[0]:
            r = os.read(fd, 64)
            if len(r) >= 4 and r[0] == RID and r[1] == cmd:
                if r[2] & 0x80: return 'ocupado'
                if r[3] == idx: return r
    return None

def ler(fd, cmd, n):
    for _ in range(5):
        limpar(fd); os.write(fd, pacote(cmd, 1, 0, 0, b'')); got = {}; total = 1; fim = time.time() + 1
        while time.time() < fim and len(got) < total:
            if select.select([fd], [], [], 0.25)[0]:
                r = os.read(fd, 64)
                if r[0] == RID and r[1] == cmd and not r[2] & 0x80:
                    total = max(1, r[2] & 0x7f); got[r[3]] = r[5:5 + min(14, r[4] & 15)]
            elif got: break
        d = b''.join(got[i] for i in sorted(got))
        if len(got) == total and len(d) >= n: return d[:n]
        time.sleep(0.1)
    raise SystemExit(f'sem resposta para 0x{cmd:02x} (teclado desligado/dormindo?)')

def gravar(fd, cmd, payload):
    total = (len(payload) + 13) // 14
    for i in range(total):
        p = pacote(cmd, total, i, 0, payload[i * 14:(i + 1) * 14])
        for tent in range(5):
            time.sleep(0.015); limpar(fd); os.write(fd, p)
            r = esperar(fd, cmd, i, 1500)
            if r and r != 'ocupado': break
        else:
            raise SystemExit(f'sem confirmação: cmd 0x{cmd:02x} pacote {i}/{total}')

def main():
    h = sys.argv[1].lstrip('#'); r, g, b = bytes.fromhex(h)
    dev = achar()
    if not dev: raise SystemExit('receptor do teclado não encontrado')
    fd = os.open(dev, os.O_RDWR)
    try:
        perfil = bytearray(ler(fd, 0x44, 128))
        if perfil[0x7e:0x80] != b'\x5a\xa5' or perfil[0x38:0x3a] != b'\xff\xff':
            raise SystemExit('perfil inválido ou teclado dormindo: aperte uma tecla e tente de novo')
        gravar(fd, 0x02, bytes([r] * 126 + [g] * 126 + [b] * 126))   # planos R, G, B de 126 LEDs
        perfil[0x09], perfil[0x0a], perfil[0x0b] = 1, 21, 0x20           # Self-define, efeito 21, grupo 0x20
        time.sleep(0.06)
        gravar(fd, 0x04, bytes(perfil))
    finally:
        os.close(fd)

main()
